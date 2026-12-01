"""Prueba de rendimiento de la API de Talos (RNF-03: el feed debe responder en menos de 1 segundo)."""
import random
from locust import HttpUser, task, between


class Lector(HttpUser):
    wait_time = between(1, 3)   # pausa entre acciones de un lector real

    def on_start(self):
        r = self.client.get("/events/feed?dias=60&limite=100", name="/events/feed")
        self.eventos = [e["id"] for e in r.json()] if r.ok else []

    @task(3)
    def feed(self):
        self.client.get("/events/feed?dias=60&limite=100", name="/events/feed")

    @task(2)
    def detalle(self):
        if self.eventos:
            self.client.get(f"/events/{random.choice(self.eventos)}", name="/events/{id}")

    @task(1)
    def estadisticas(self):
        self.client.get("/stats/medios", name="/stats/medios")