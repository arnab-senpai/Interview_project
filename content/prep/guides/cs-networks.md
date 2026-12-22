---
id: cs-networks
title: "Networks: what happens when you press Enter"
track: cs
kind: chapter
format: lesson
minutes: 40
summary: "Follow one web page from the address bar to the server and back: DNS, IP, TCP and UDP, TLS and HTTP. It is the most useful networks question to be able to answer, and it holds all the others."
sources:
  - { title: "MDN, Populating the page: how browsers work", url: "https://developer.mozilla.org/en-US/docs/Web/Performance/Guides/How_browsers_work" }
  - { title: "RFC 9846, the TLS protocol version 1.3 (July 2026, replaces RFC 8446)", url: "https://datatracker.ietf.org/doc/html/rfc9846.html" }
  - { title: "MDN, How the web works", url: "https://developer.mozilla.org/en-US/docs/Learn/Getting_started_with_the_web/How_the_Web_works" }
  - { title: "The sweet shop, its address and the timings are made up for this lesson" }
lastVerified: 2026-12-22
---

## Before you start

You need no earlier knowledge. By the end you can answer "What happens when you type an address and press Enter?" in two minutes, and stop at any step to say more.

## The situation: ordering sweets by letter

You want a box of sweets from a shop in another city, and you only know its name. So you look up the address in a directory. You ring, to check that somebody is there. You agree on a secret word, so that nobody else can read your order. Only then do you send the order, and the box comes back.

A browser does the same four things:

```text
1. DNS    name -> address         "Where is mithai.example?"   "At 203.0.113.7"
2. TCP    is somebody there?      "Hello?"  "Hello, yes."  "Good."
3. TLS    prove it, and lock it   "Show me your certificate. Here is my half of the key."
4. HTTP   the order itself        "GET /menu"                   "200 OK, here it is"
```

:::think
Each of these steps needs at least one trip to the other side and back. If one round trip takes 100 ms, how long does it take until the first piece of the page arrives? Count before you read on.
:::

One for the name, one for TCP, one for TLS, and one for the page: about 400 ms, and nobody has drawn anything yet. That is why connections are kept open and reused, and why names are remembered.

## Step 1: DNS, the directory

Computers find each other by **IP address**, such as 203.0.113.7. People remember names. **DNS** turns the name into the address.

Your browser asks its own memory first, then the operating system, and then a **resolver**, usually run by your internet provider. If the resolver does not know, it asks its way down: the root servers know who is responsible for `.example`, that one knows who is responsible for `mithai.example`, and that one has the address.

Each answer comes with a **TTL**, a time for which you may remember it. A long TTL means fewer questions. It also means that people go to the old address for longer after a move.

## Step 2: IP and TCP, getting the parcels there

**IP** carries small parcels, called **packets**, from address to address. It makes no promises. A packet can get lost, arrive twice, or overtake another.

**TCP** makes a reliable line out of that. It numbers the bytes, the other side confirms what has arrived, and what is not confirmed is sent again. It begins with the **three-way handshake**:

```text
browser                        server
   | ---- SYN: "hello?" -------> |
   | <--- SYN-ACK: "yes, hello" -|
   | ---- ACK: "good" ---------> |      now both know that both can hear
```

:::think
Why three messages, and not two? What does the server not know after it has said "yes, hello"?
:::

After two messages the browser knows that both directions work. The server does not know yet whether its answer arrived. The third message tells it.

The address leads to the computer, and the **port** leads to the program on it. A web server listens on 443 for HTTPS, or on 80 for plain HTTP. It is like a flat number in a big building.

### UDP: a postcard

**UDP** sends a packet and forgets it. There is no handshake, no confirmation, and no order.

| | TCP | UDP |
| --- | --- | --- |
| Before the first data | a handshake | nothing |
| Lost packets | sent again | gone, unless the program cares |
| Order | kept | not promised |
| Good for | pages, files, payments, chat messages | live calls, games, DNS questions |

In a video call, a missing tenth of a second is better skipped than delivered two seconds later. That is the whole reason to choose UDP: **when late is worse than lost**.

The newest version of HTTP, HTTP/3, runs over UDP as well. It brings its own confirmations, in a layer called QUIC, so that one lost packet does not hold up everything else.

## Step 3: TLS, the sealed envelope

The S in HTTPS is **TLS**. It gives you three things:

1. **Nobody can read it** on the way.
2. **Nobody can change it** without being noticed.
3. **You are talking to the right one.** The server shows a **certificate**, signed by an organisation that your browser already trusts.

Two kinds of keys work together. With a **public and private key pair**, two strangers can prove who they are and agree on a secret, in the open. That is slow. So they use it only at the start, to agree on one **shared key**, and that fast key protects everything afterwards.

With TLS 1.3 this takes one round trip.

## Step 4: HTTP, the order

A request says what you want, and the answer says how it went. In HTTP/1.1 both are plain text with a fixed form. Newer versions pack the same parts more tightly.

```text
GET /menu?city=pune HTTP/1.1            HTTP/1.1 200 OK
Host: mithai.example                    Content-Type: application/json
Accept: application/json                Cache-Control: max-age=60
Cookie: session=8f2c
                                        {"items": ["laddu", "barfi"]}
```

**Methods** say what kind of request it is:

| Method | Meaning | Can you send it twice without harm? |
| --- | --- | --- |
| `GET` | give me this | yes, it changes nothing |
| `POST` | here is something new | no, you may get two orders |
| `PUT` | this is how it should be now | yes, the second one changes nothing more |
| `DELETE` | remove this | yes, it is gone after the first |

The word for the last column is **idempotent**. It matters when the answer got lost and you do not know whether the server did it.

**Status codes** come in families:

| Code | Who has to do something | Examples |
| --- | --- | --- |
| 2xx | nobody, it worked | 200 OK, 201 created |
| 3xx | look somewhere else | 301 moved for good, 304 your copy is still right |
| 4xx | the one who asked | 400 bad request, 401 who are you?, 403 not allowed, 404 not here, 429 too many |
| 5xx | the server | 500 it broke, 503 too busy or closed |

HTTP has no memory. Every request stands alone. So how does the shop know that you are still signed in? The server gives you a **cookie** when you sign in, and the browser sends it along with each request.

## The layers

Each step used the one below it, and did not care how it works. That is what "layers" means.

| Layer | Its job | Example |
| --- | --- | --- |
| Application | what the programs say to each other | HTTP, DNS |
| Transport | from program to program | TCP, UDP |
| Network | from computer to computer, over many hops | IP |
| Link | over one cable or one radio | Ethernet, Wi-Fi |

Textbooks also teach the **OSI model** with seven layers: physical, data link, network, transport, session, presentation, application. Know the names for a multiple-choice test. In practice people talk about "layer 4", TCP, and "layer 7", HTTP.

:::qa
? What does the browser do when the page has arrived?
It reads the HTML, finds out that it needs styles, scripts and pictures, and fetches those as well, over the connection that is already open. Then it works out where everything goes, and draws it.
? What is a load balancer, in one sentence?
A server in front of the real servers that hands each request to one of them.
? What is the difference between 401 and 403?
401 means that the server does not know who you are. Sign in and try again. 403 means that it knows you, and the answer is no.
? What is a private address?
Addresses such as 192.168.x.x are used inside homes and offices, again and again. The router swaps them for its own public address on the way out. That is called NAT.
? Do I need to know how routing works?
For most software roles, no. "Each router knows the next hop towards an address" is enough.
:::

## Try it

:::exercise Read a request
A server gets the request as text. Write `read_request(text)`, which returns the method, the path, and the headers as a dictionary.

- The first line is `METHOD path version`.
- After it comes one header in each line, `Name: value`, until an empty line. After that comes the body, which you leave alone.
- Header names do not care about capital letters, so store them in small letters.
--- starter python
```python
def read_request(text: str) -> tuple[str, str, dict[str, str]]:
    ...   # your code
```
--- examples
```python
def test_a_get():
    """A GET with two headers"""
    text = "GET /menu HTTP/1.1\nHost: mithai.example\nAccept: application/json\n\n"
    assert read_request(text) == ("GET", "/menu", {"host": "mithai.example", "accept": "application/json"})
```
--- tests
```python
def test_a_colon_in_the_value():
    """The value itself may have a colon in it, as in a port"""
    assert read_request("GET / HTTP/1.1\nHost: localhost:8000\n\n")[2] == {"host": "localhost:8000"}

def test_the_body_is_left_alone():
    """A line in the body that looks like a header is not a header"""
    text = "POST /orders HTTP/1.1\nHost: mithai.example\n\nnote: no nuts"
    assert read_request(text) == ("POST", "/orders", {"host": "mithai.example"})

def test_no_headers():
    """Only the first line"""
    assert read_request("GET / HTTP/1.0\n\n") == ("GET", "/", {})
```
--- hint
Cut the text at the first empty line. Then split the first part into lines.
--- hint
`text.split("\n\n", 1)[0]` is everything before the body. For a header, split at the **first** colon only: `line.split(":", 1)`.
--- answer
```python
def read_request(text: str) -> tuple[str, str, dict[str, str]]:
    first, *lines = text.split("\n\n", 1)[0].split("\n")
    method, path, _version = first.split(" ")
    headers = {}
    for line in lines:
        name, value = line.split(":", 1)
        headers[name.lower()] = value.strip()
    return method, path, headers
```
Real requests end their lines with `\r\n`, and real servers also set a limit on how long the headers may be. Otherwise somebody will send them for ever.
:::

:::exercise Where is it broken?
Name the step, DNS, TCP, TLS or HTTP, for each message.

1. "This site's certificate has expired."
2. "Server not found."
3. "404 Not Found."
4. "Connection refused."
5. "503 Service Unavailable."
--- answer
1. TLS. The connection stands, and the server cannot prove who it is.
2. DNS. The name has no address, or the resolver did not answer.
3. HTTP. Everything below it worked. The server is there, and this path is not.
4. TCP. The computer answered, and no program listens on that port.
5. HTTP. A server answered, and says that it cannot do the work right now.

Going through the steps in this order is also a good way to look for a real fault.
:::

## Your toolbox

- Name, line, lock, order: DNS, TCP, TLS, HTTP. Each costs about one round trip.
- IP carries packets without promises. TCP adds order and repeats what was lost. UDP does not.
- UDP is for when late is worse than lost.
- A port leads to a program. 443 is HTTPS.
- 4xx: the one who asked must change something. 5xx: the server must.
- `GET`, `PUT` and `DELETE` can be repeated. `POST` cannot, without extra care.

## Interview notes

### The two-minute answer: what happens when you press Enter?

1. The browser looks for the address of the name: its own cache, the system, then a DNS resolver.
2. It opens a TCP connection to that address, port 443, with a three-way handshake.
3. They do the TLS handshake: the server proves itself with a certificate, and both agree on a shared key.
4. The browser sends an HTTP `GET` with its headers and cookies.
5. The request may pass a CDN and a load balancer. An application server handles it, perhaps asks a database, and answers with a status, headers and HTML.
6. The browser reads the HTML, fetches styles, scripts and pictures, and draws the page.

Then ask: "Shall I go deeper into one of these?"

### The questions they ask

**TCP or UDP?** TCP has a handshake, keeps the order and repeats lost data. UDP has none of that and less delay. Pages and payments use TCP. Live calls and games use UDP.

**Why a three-way handshake?** So that each side knows that the other can hear it. Two messages prove it only to the client.

**HTTP or HTTPS?** HTTPS is HTTP inside TLS. It hides the content, notices changes, and proves who the server is.

**How do the two kinds of encryption work together?** Public-key methods prove identity and agree on a shared key. The fast shared key then protects the data.

**What is DNS, and what is a TTL?** The directory from names to addresses. The TTL says how long an answer may be remembered.

**PUT or POST?** `PUT` sets something to a given state, and twice is the same as once. `POST` creates something new each time.

**HTTP has no state. How do you stay signed in?** A cookie or a token goes along with every request, and the server looks up or checks who it belongs to.

**Which layer do TCP, IP and HTTP belong to?** Transport, network and application.
