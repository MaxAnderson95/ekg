// A proxy in front of the API server of the current context that misbehaves on request:
//
//	go run dev/fault/main.go 18998
//	curl -sk --http2 "https://127.0.0.1:18998/fault?status=503&only=watch"
//
// Each such call replaces the faults of the one before and says what was asked since. Faults:
// status=CODE (with only=watch or only=list), watch=end, watch=gone, goaway=1, changes_ms=N,
// base=/PREFIX, and log=1. Point a kubeconfig at it with insecure-skip-tls-verify and any token.
package main

import (
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"log"
	"math/big"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"os/exec"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"
)

type user struct {
	Cert string `json:"client-certificate-data"`
	Key  string `json:"client-key-data"`
}

func main() {
	out, err := exec.Command("kubectl", "config", "view", "--raw", "--minify", "-o", "json").Output()
	if err != nil {
		log.Fatal(err)
	}
	var c struct {
		Clusters []struct{ Cluster struct{ Server string } }
		Users    []struct{ User user }
	}
	json.Unmarshal(out, &c)
	cert, _ := base64.StdEncoding.DecodeString(c.Users[0].User.Cert)
	key, _ := base64.StdEncoding.DecodeString(c.Users[0].User.Key)
	pair, err := tls.X509KeyPair(cert, key)
	if err != nil {
		log.Fatal(err)
	}
	up, _ := url.Parse(c.Clusters[0].Cluster.Server)
	p := httputil.NewSingleHostReverseProxy(up)
	p.FlushInterval = -1
	p.ErrorLog = log.New(os.Stderr, "", 0)
	p.Transport = &http.Transport{TLSClientConfig: &tls.Config{InsecureSkipVerify: true, Certificates: []tls.Certificate{pair}}, ForceAttemptHTTP2: true, MaxIdleConnsPerHost: 200}
	var mu sync.Mutex
	f := url.Values{}
	get := func(k string) string { mu.Lock(); defer mu.Unlock(); return f.Get(k) }
	var watches, lists, total, live atomic.Int64
	h := func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/fault" {
			mu.Lock()
			f = r.URL.Query()
			mu.Unlock()
			fmt.Fprintf(w, "watches=%d lists=%d total=%d live=%d\n", watches.Swap(0), lists.Swap(0), total.Swap(0), live.Load())
			return
		}
		total.Add(1)
		live.Add(1)
		defer live.Add(-1)
		watch := r.URL.Query().Get("watch") != ""
		if watch {
			watches.Add(1)
		} else if r.Method == "GET" {
			lists.Add(1)
		}
		if base := get("base"); base != "" {
			if !strings.HasPrefix(r.URL.Path, base) {
				http.Error(w, "no base", 404)
				return
			}
			r.URL.Path = strings.TrimPrefix(r.URL.Path, base)
		}
		if get("log") != "" {
			log.Println(r.Method, r.URL.String(), r.Header["Impersonate-User"], r.Header["Impersonate-Group"], r.Header["Impersonate-Uid"])
		}
		if s, _ := strconv.Atoi(get("changes_ms")); s > 0 && r.Method != "GET" {
			time.Sleep(time.Duration(s) * time.Millisecond)
		}
		if get("goaway") != "" {
			w.Header().Set("Connection", "close")
		}
		if s, _ := strconv.Atoi(get("status")); s > 0 && (get("only") == "" || (get("only") == "watch") == watch) && r.Method == "GET" {
			w.Header().Set("Retry-After", "1")
			w.WriteHeader(s)
			fmt.Fprint(w, `{"message":"busy"}`)
			return
		}
		if watch && get("watch") == "end" {
			w.WriteHeader(200)
			return
		}
		if watch && get("watch") == "gone" {
			w.WriteHeader(410)
			return
		}
		p.ServeHTTP(w, r)
	}
	k, _ := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	t := x509.Certificate{SerialNumber: big.NewInt(1), NotAfter: time.Now().Add(24 * time.Hour), DNSNames: []string{"localhost"}}
	der, _ := x509.CreateCertificate(rand.Reader, &t, &t, &k.PublicKey, k)
	s := http.Server{Addr: "127.0.0.1:" + os.Args[1], Handler: http.HandlerFunc(h), TLSConfig: &tls.Config{Certificates: []tls.Certificate{{Certificate: [][]byte{der}, PrivateKey: k}}, NextProtos: []string{"h2"}}}
	s.HTTP2 = &http.HTTP2Config{MaxConcurrentStreams: 100}
	log.Fatal(s.ListenAndServeTLS("", ""))
}
