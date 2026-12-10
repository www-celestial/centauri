# Services, routes et commandes par annotation

La tâche : une petite app de tâches dont les handlers reçoivent ce dont ils ont besoin sans l'importer, un envoi de
mails, une horloge, la fonction qui prévient les partenaires, remplacés par une imitation dans un test en une ligne ;
dont les routes sont déclarées au-dessus de leurs handlers plutôt que dans une liste ; et dont le programme a des
commandes, `count` et `greet`, lancées depuis la ligne de commande après le même démarrage que le serveur. Toute l'app
est dans [`examples/tasks`](https://github.com/www-celestial/centauri/tree/main/examples/tasks), avec ses tests. Elle
repose sur les annotations de Cesia et sur `std/inject` : le chapitre Annotations du livre de Cesia dit comment ils
marchent.

## 1. L'app

```cesia norun
(* src/tasks/tasks.ce *)
use deps/www-celestial/cepheus/cesia/cepheus
use deps/www-celestial/centauri/src/api
use deps/www-celestial/centauri/src/app {Command, Get, Post}
use deps/www-celestial/centauri/src/auth
use std/check
use std/inject {Maker, Service}
use std/text
use std/value

Kind = app.Kind("task", {Tenant: cepheus.Link(), Title: cepheus.Text()}, title = "Title")
Task = check.Record({Id: check.Id(), Title: check.Text()})

@Service
defn Tidy(title)
  t = text.Trim(title)
  if t == "" t else "$(text.Upper(text.Slice(1, 1, t)))$(text.Slice(2, value.Len(t), t))" end
end

@Maker
NewGreeting(settings) = name -> "Hello, $(name), from $(settings.Origin)!"

@Get("/tasks", Out = api.Page(Task, 20), Role = "member")
listed(r) = cepheus.Find(2, (n, t) -> {Where: [[n, Kind.Tenant, r.User.Tenant], [n, Kind.Title, t]], Give: {Id: n, Title: t}, Sort: [n],
  Limit: r.Limit, After: r.After}, r.Db)

@Post("/tasks", Body = check.Record({Title: check.Text(1, 200)}), Out = Task, Role = "member")
defn add(r, x, tidy)
  made = cepheus.Insert(Kind, {Tenant: r.User.Tenant, Title: tidy(x.Title)}, r.Db, by = r.User.Id, why = r.Why)?
  app.Own(Kind, made, r)
end

@Get("/hello", Out = check.Record({Text: check.Text()}), Role = api.Public)
hello(r, greeting) = {Text: greeting("world")}

@Command("count", Help = "Prints how many tasks there are, of every tenant.")
defn count(args, env)
  found = cepheus.Find(2, (n, t) -> {Where: [[n, Kind.Title, t]], Give: {Id: n}}, env.Db)?
  "$(value.Len(found)) tasks"
end

@Command("greet", Help = "Says hello: greet NAME.")
greet(args, env, greeting) = greeting(if value.Len(args) > 0 args[1] else "world" end)

App = app.Of([auth.Module(), app.Module("tasks", kinds = [Kind], from = ["src/tasks"])], name = "tasks", defaults = {Tenancy: "single"})
```

Trois sortes d'étiquettes, chacune sur la ligne au-dessus de ce qu'elle déclare :

- `@Get`, `@Post`, `@Put`, `@Patch` et `@Delete` déclarent une route : l'endpoint, avec les options de `api.Get` et des
  autres écrites avec une majuscule, et le handler en dessous. `@Serve(e.Pay)` fait de même pour un endpoint gardé dans
  un package de contrats, que les pages lisent aussi.
- `@Service` et `@Maker` (de `std/inject`) déclarent un service : `Tidy` est le service `tidy` ; `NewGreeting` fabrique
  le service `greeting`, une fois, au démarrage.
- `@Command` déclare une commande du programme de l'app.

`app.Module("tasks", from = ["src/tasks"])` prend les routes et les commandes étiquetées dans le package `src/tasks`,
le chemin tel que son `use` le nomme. Rien d'autre ne les liste.

## 2. Les services par nom

La règle, en une phrase : **Centauri appelle un handler avec `r`, puis son entrée quand l'endpoint en prend une, puis,
pour chaque paramètre après eux sans valeur par défaut, le service de ce nom.** `add(r, x, tidy)` reçoit le service
`tidy` ; `hello(r, greeting)` reçoit `greeting`. La même règle vaut pour un écran live, `(s, args, ...)`, un job,
`(job, env, ...)`, et une commande, `(args, env, ...)`.

Sa forme simple est une closure faite une fois au démarrage : `hello(r, greeting)` servi est `r -> hello(r, greeting)`,
avec `greeting` lu une fois dans les services. Une requête ne cherche rien. Un handler qui ne demande aucun service est
gardé tel quel.

D'où viennent les services, le dernier gagnant :

| D'où | Écrit |
|---|---|
| les étiquettes des packages de l'app | `@Service`, `@Maker` (`std/inject`) ; `app.Of(from = [...])` ne garde que ceux de certains packages |
| un module | `app.Module("hooks", provide = {tell: Later})` |
| l'app | `app.Of([...], provide = {tell: myTell})` |
| un test | `apptest.Start(App, provide = {tell: fake})` |

Une fonction sous `New` et une majuscule est un fabricant (*maker*) : `provide = {NewPayments: (settings) ->
pay.Client(settings.PayKey)}` fabrique `payments` une fois, à partir des services que nomment ses paramètres. Centauri
en donne deux : `settings`, ceux de l'app, et `env`, ce que partagent les requêtes, **sans** `Db` ni `ReadDb` : un
service atteint la base par le `r` qu'il reçoit, à chaque appel, pour qu'un GET garde son jeton qui ne fait que lire, et
qu'un service fabriqué une fois ne garde les données d'aucun tenant.

## 3. Quand le démarrage s'arrête

Tout problème arrête le démarrage d'un coup, une ligne chacun, avant que l'app serve. Si l'app était mal écrite de
quatre façons, un paramètre `tidi`, deux modules qui fournissent tous deux `tell`, un fabricant qui donne un `Err`, deux
fabricants qui se demandent l'un l'autre, il dirait :

```text
$ cesia do serve
centauri: POST /tasks (add) asks for tidi, and nothing gives it (did you mean tidy?).
centauri: tell is provided by the module hooks and by the module bus: choose one with provide = {tell: ...}.
centauri: src/tasks.NewGreeting: The setting Origin is missing.
centauri: a needs b needs a: a cycle.
```

Un nom mal tapé vient avec le nom proche ; deux modules qui fournissent un même nom arrêtent le démarrage tant que l'app
ou un test n'a pas choisi ; l'`Err` d'un fabricant est son message, jamais la valeur d'un réglage.

## 4. Les commandes

`app.Run(App)` sert, sauf si la ligne de commande nomme une commande de l'app : il la lance alors après le même
démarrage (réglages, base, migrations, services) et s'arrête. `help` les liste, à partir de leurs étiquettes :

```text
$ cesia run --allow native=cepheus,ffi=sodium,env src/main.ce help
The commands of tasks:
  count  Prints how many tasks there are, of every tenant.
  greet  Says hello: greet NAME.
$ cesia run --allow native=cepheus,ffi=sodium,env src/main.ce greet Ada
Hello, Ada, from http://localhost:8080!
$ cesia run --allow native=cepheus,ffi=sodium,env src/main.ce gret
centauri: gret is no command of tasks. The commands:
  count  Prints how many tasks there are, of every tenant.
  greet  Says hello: greet NAME.
```

Une commande donne une valeur, affichée sauf si elle est missing, ou un `Err`, qui termine le programme avec 1. Une app
sans commandes sert quoi que dise sa ligne de commande, comme avant. La forme simple de l'étiquette est
`app.Command("count", Help = "...", Run = count)` dans les `commands` d'un module, ou dans ceux de l'app.

## 5. Ses tests

Un test remplace un service dans sa propre app, et lance une commande comme la ligne de commande le ferait :

```cesia norun hide=code
(* For the check of this page: the package src/tasks of examples/tasks, unknown here. *)
use std/json
tasks = json.Parse("{}")!
```

```cesia norun
(* tests/tasks.test.ce, beside use src/tasks *)
use deps/www-celestial/centauri/src/apptest
use std/list

route(name) = list.FindFirst(e -> e.Name == name, tasks.App.Endpoints)

isAServiceSwapped() = apptest.Start(tasks.App, provide = {greeting: name -> "hi $(name)"})?.Anyone().Call(route("GET /hello"))?.Text == "hi world"

defn isACommandRun()
  t = apptest.Start(tasks.App)?
  t.Command("greet", ["Ada"]) == "Hello, Ada, from http://app.test!"
end
```

Un test unitaire n'a besoin d'aucun démarrage : un handler est une fonction, `hello(r, name -> "hi")`. Deux tests dans
un même processus ont chacun leur app et leurs services : rien n'est partagé.

Les tutoriels, à partir de [Votre première API](first-api.md), étiquettent leurs routes aussi :
`@app.Serve(e.AddClient)` au-dessus de chaque handler, son endpoint gardé dans le package des contrats que lisent les
pages ; [Les bases](basics.md) écrit l'endpoint dans l'étiquette elle-même, `@Get("/hello", ...)`. Les tests de [Des
tests sans serveur ni Docker](testing.md) sont les mêmes.
