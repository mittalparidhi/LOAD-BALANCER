from fastapi import FastAPI

app = FastAPI()


@app.get("/")
def home():
    return { "message": "Hello from Server 3" }
