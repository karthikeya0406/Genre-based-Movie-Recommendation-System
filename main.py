from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from database import Base, engine, SessionLocal
from models import User, Preference
from auth import hash_password, verify_password, create_token
from recommender import recommend_by_genre

Base.metadata.create_all(bind=engine)

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class RegisterReq(BaseModel):
    email: str
    password: str
    age: int

class LoginReq(BaseModel):
    email: str
    password: str

class PrefReq(BaseModel):
    user_id: int
    genres: list[str]

@app.post("/register")
def register(data: RegisterReq, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(400, "User exists")

    user = User(
        email=data.email,
        password=hash_password(data.password),
        age=data.age
    )
    db.add(user)
    db.commit()
    return {"message": "Registered"}

@app.post("/login")
def login(data: LoginReq, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not verify_password(data.password, user.password):
        raise HTTPException(401, "Invalid")

    token = create_token({"user_id": user.id})
    return {"token": token, "user_id": user.id, "age": user.age}

@app.post("/set-preferences")
def set_prefs(data: PrefReq, db: Session = Depends(get_db)):
    pref = db.query(Preference).filter(
        Preference.user_id == data.user_id
    ).first()

    if pref:
        pref.genres = ",".join(data.genres)   # update old row
    else:
        pref = Preference(
            user_id=data.user_id,
            genres=",".join(data.genres)
        )
        db.add(pref)

    db.commit()
    return {"ok": True}

@app.post("/recommend-for-user")
def recommend(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).get(user_id)
    pref = db.query(Preference).filter(Preference.user_id == user_id).first()
    if not pref:
        return []
    genres = pref.genres.split(",")
    return recommend_by_genre(genres, user.age)