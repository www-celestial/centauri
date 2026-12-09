# Services, routes and commands by annotation

The task: a small app of tasks whose handlers get what they need without importing it, a mailer, a clock, the function
that tells the partners, swapped for a fake in a test in one line; whose routes are declared above their handlers rather
than in a list; and whose program has commands, `count` and `greet`, run from the command line after the same start as
the server. The whole app is in
[`examples/tasks`](https://github.com/www-celestial/centauri/tree/main/examples/tasks), with its tests. It stands on
Cesia's annotations and `std/inject`: the chapter Annotations of Cesia's book says how they work.

## 1. The app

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

Three kinds of labels, each on the line above what it declares:

- `@Get`, `@Post`, `@Put`, `@Patch` and `@Delete` declare a route: the endpoint, with the options of `api.Get` and the
  others written with a capital, and the handler under it. `@Serve(e.Pay)` does the same for an endpoint kept in a
  package of contracts, which the pages read too.
- `@Service` and `@Maker` (from `std/inject`) declare a service: `Tidy` is the service `tidy`; `NewGreeting` makes the
  service `greeting`, once, at the start.
- `@Command` declares a command of the app's program.

`app.Module("tasks", from = ["src/tasks"])` takes the routes and the commands labelled in the package `src/tasks`, the
path as its `use` names it. Nothing else lists them.

## 2. Services by name

The rule, in one sentence: **Centauri calls a handler with `r`, then its input when the endpoint takes one, then, for
each parameter after them without a default, the service of that name.** `add(r, x, tidy)` gets the service `tidy`;
`hello(r, greeting)` gets `greeting`. The same rule holds for a live screen, `(s, args, ...)`, a job, `(job, env, ...)`,
and a command, `(args, env, ...)`.

Its plain form is a closure made once at the start: `hello(r, greeting)` served is `r -> hello(r, greeting)`, with
`greeting` read once from the services. A request looks nothing up. A handler that asks for no service is kept as it is.

Where services come from, the last winning:

| From | Written |
|---|---|
| the labels of the app's packages | `@Service`, `@Maker` (`std/inject`); `app.Of(from = [...])` keeps those of some packages only |
| a module | `app.Module("hooks", provide = {tell: Later})` |
| the app | `app.Of([...], provide = {tell: myTell})` |
| a test | `apptest.Start(App, provide = {tell: fake})` |

A function under `New` and a capital is a maker: `provide = {NewPayments: (settings) -> pay.Client(settings.PayKey)}`
makes `payments` once, from the services its parameters name. Centauri gives two: `settings`, the app's, and `env`,
what the requests share **without** `Db` and `ReadDb`: a service reaches the database through the `r` it is given,
per call, so that a GET keeps its token that reads only, and a service made once holds no tenant's data.

## 3. When the start stops

Every problem stops the start at once, one line each, before the app serves. Were the app written wrong in four ways,
a parameter `tidi`, two modules that both provide `tell`, a maker that gives an `Err`, two makers that ask each other,
it would say:

```text
$ cesia do serve
centauri: POST /tasks (add) asks for tidi, and nothing gives it (did you mean tidy?).
centauri: tell is provided by the module hooks and by the module bus: choose one with provide = {tell: ...}.
centauri: src/tasks.NewGreeting: The setting Origin is missing.
centauri: a needs b needs a: a cycle.
```

A name typed wrong comes with the near one; two modules that provide one name stop the start until the app or a test
chooses; a maker's `Err` is its message, never a value of a setting.

## 4. Commands

`app.Run(App)` serves, unless the command line names a command of the app: then it runs it after the same start
(settings, database, migrations, services) and ends. `help` lists them, made from their labels:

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

A command gives a value, printed unless missing, or an `Err`, which ends the program with 1. An app without commands
serves whatever its command line says, as before. The plain form of the label is
`app.Command("count", Help = "...", Run = count)` in a module's `commands`, or in the app's.

## 5. Its tests

A test swaps a service in its own app, and runs a command as the command line would:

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

A unit test needs no container at all: a handler is a function, `hello(r, name -> "hi")`. Two tests in one process
each have their own app and their own services: nothing is shared.

## 6. Beside Spring Boot

```java
// Spring Boot: a bean found by scanning, injected by type into the constructor; a route by its mapping
@Service
class Greeting {
  private final String origin;
  Greeting(@Value("${app.origin}") String origin) { this.origin = origin; }
  String hello(String name) { return "Hello, " + name + ", from " + origin + "!"; }
}

@RestController
class Hello {
  private final Greeting greeting;
  Hello(Greeting greeting) { this.greeting = greeting; }
  @GetMapping("/hello") Map<String, String> hello() { return Map.of("Text", greeting.hello("world")); }
}

@Component
class Greet implements CommandLineRunner {
  public void run(String... args) { /* runs at every start, whatever the command line */ }
}
```

| | Spring Boot | Centauri |
|---|---|---|
| A service is | a bean: a class, found by scanning the class path | a value or a function, labelled `@Service`, or given by `provide` |
| Asked by | its type, in a constructor or a field | the name of a parameter of the handler |
| Made | at the start, through reflection and proxies | at the start, once, by `std/inject`; a closure per route |
| A test swaps it with | `@MockBean`, a new context | `apptest.Start(App, provide = {...})`, one app per test |
| Commands | `CommandLineRunner`, every one at every start | `@Command`, the one the command line names |

FastAPI is the nearest: `Depends` gives a route's parameters their values, and its routes are decorators. Go has no
container: `google/wire` and `uber-go/fx` write or make the calls, a constructor `NewX` for each service, the names
Centauri's makers take.

The next chapters, from [Your first API](first-api.md) on, write their routes in lists; each list can be labels instead,
as here, and the tests of [Tests without a server or Docker](testing.md) are the same.
