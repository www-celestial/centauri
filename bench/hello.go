// /hello on Go's net/http, the reference of bench/run.sh workers: a JSON of one field, as bench/serve.ce answers it.
package main

import (
	"encoding/json"
	"log"
	"net/http"
	"os"
)

type hello struct {
	Text string `json:"Text"`
}

func main() {
	http.HandleFunc("/hello", func(w http.ResponseWriter, r *http.Request) {
		b, _ := json.Marshal(hello{Text: "Hello"})
		h := w.Header()
		h["Content-Type"] = []string{"application/json"}
		h["X-Content-Type-Options"] = []string{"nosniff"}
		w.Write(b)
	})
	log.Fatal(http.ListenAndServe("127.0.0.1:"+os.Getenv("PORT"), nil))
}
