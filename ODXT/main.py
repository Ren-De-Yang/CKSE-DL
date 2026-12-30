from client import Client
from server import Server

client, server = Client(), Server()

server.store(client.update("add", "diabetes", 3))
server.store(client.update("add", "hypertension", 3))

query = ["diabetes", "hypertension"]
print("新增後  :", client.resolve(server.search(client.search_token(query)), query))

server.store(client.update("del", "hypertension", 3))
print("刪除後  :", client.resolve(server.search(client.search_token(query)), query))
