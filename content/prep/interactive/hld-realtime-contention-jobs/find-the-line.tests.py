def _world(many=2):
    hub = Hub()
    return (hub, *[Server(hub) for _ in range(many)])

def _publish(hub, topic, text, want):
    got = hub.publish(topic, text)
    assert got == want, f"publish({topic!r}) reached {got} servers, expected {want}"

def _sent(server, want):
    assert server.sent == want, f"This server has sent {server.sent}, expected {want}"

def test_only_where_somebody_listens():
    """Three servers. Order 7 interests people on two of them, and the third hears nothing"""
    hub, a, b, c = _world(3)
    a.open("asha", "order 7")
    a.open("anil", "order 7")
    b.open("meena", "order 7")
    c.open("ravi", "order 8")
    _publish(hub, "order 7", "on the way", 2)
    _sent(a, [("anil", "on the way"), ("asha", "on the way")])
    _sent(b, [("meena", "on the way")])
    _sent(c, [])

def test_nobody_listens():
    """Nobody has the app open. That's no error"""
    hub, a = _world(1)
    _publish(hub, "order 9", "on the way", 0)

def test_one_of_two_leaves():
    """Asha and Anil are on the same server. Asha closes the app, and Anil still hears it"""
    hub, a = _world(1)
    a.open("asha", "order 7")
    a.open("anil", "order 7")
    a.close("asha", "order 7")
    _publish(hub, "order 7", "on the way", 1)
    _sent(a, [("anil", "on the way")])

def test_last_one_leaves():
    """Nobody on this server is waiting any more, so it isn't told"""
    hub, a, b = _world()
    a.open("asha", "order 7")
    b.open("meena", "order 7")
    a.close("asha", "order 7")
    _publish(hub, "order 7", "on the way", 1)
    b.close("meena", "order 7")
    _publish(hub, "order 7", "delivered", 0)

def test_come_back():
    """Asha closes the app and opens it again"""
    hub, a = _world(1)
    a.open("asha", "order 7")
    a.close("asha", "order 7")
    a.open("asha", "order 7")
    _publish(hub, "order 7", "delivered", 1)
    _sent(a, [("asha", "delivered")])
