
from fastapi import HTTPException
from fastapi import FastAPI, Request
import itertools        #for implement roundrobin
import httpx
import asyncio
app = FastAPI(title="distributed Load Balancer")
servers = [
    "http://localhost:8001",
    "http://localhost:8002",
    "http://localhost:8003" 
]

health_status = {server: True for server in servers }

current_index = 0

connection = {server:0 for server in servers}

algorithm_mode = 'round_robin'

async def check_health():
    while True:
        for server in servers:
            try:
                async with httpx.AsyncClient() as client:
                    r = await client.get(server, timeout =2)
                    health_status[server] = (r.status_code == 200)
            except:
                health_status[server]=False
        await asyncio.sleep(5)

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(check_health())



def get_server_round_robin():
    global current_index
    server = servers[current_index]
    current_index = (current_index +1)% len(servers)
    return server

def get_servers_least_connection():
    return min(connection, key=connection.get)

@app.get("/route")
async def route_request():
    global current_index
    healthy_servers = [s for s in servers if health_status[s]]
    if not healthy_servers:
        raise HTTPException(status_code = 503, detail = "NO healthy servers available")
    
    if algorithm_mode == "round_robin":
        server = healthy_servers[current_index % len(healthy_servers)]
        current_index +=1

    elif algorithm_mode == "least_connection":
        server = min(healthy_servers, key = lambda s:connection[s])
        connection[server]+=1
    else:
        raise HTTPException(status_code = 500, detail = "Invalid algorithm mode")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(server)
        return{"server":server, "response":response.text}
    finally:
        if algorithm_mode == "least_connection":
            connection[server] -=1
    
#switch algorithm

@app.post("/set_algorithm/{mode}")
async def set_algorithm(mode: str):
    """
    switch between load balancing algorithms:
    -round_robin
    -least_connection
    """
    global algorithm_mode
    if mode not in ["round_robin", "least_connection"]:
        raise HTTPException(status_code = 400, detail = "Invalid mode")
    algorithm_mode = mode 
    return {"message": f"agorithm switched to {mode}"}

@app.get("/health")
async def get_health():
    """Check which servers are heathy/unhealthy."""
    return health_status
        