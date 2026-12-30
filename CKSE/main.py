from client import Client
from server import Server

client, server = Client(), Server()

server.store(client.update("add", "diabetes", 3))
server.store(client.update("add", "hypertension", 3))

result = client.resolve(
    server.search(client.search_token(["diabetes", "hypertension"])),
    ["diabetes", "hypertension"],
)

print(result)
