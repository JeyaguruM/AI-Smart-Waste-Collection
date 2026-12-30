from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
from ..database import get_db
from .. import models, schemas, auth_utils

router = APIRouter(prefix="/auth", tags=["auth"])

# Admin accounts cannot be created through public registration
SELF_REGISTER_ROLES = {"CUSTOMER", "DRIVER"}

@router.post("/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: schemas.UserCreate, db: Session = Depends(get_db)):
    if user_data.role not in SELF_REGISTER_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only register as a customer or driver"
        )

    # Check if username exists
    existing_user = db.query(models.User).filter(models.User.username == user_data.username).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered"
        )
    
    # Create user
    hashed_password = auth_utils.get_password_hash(user_data.password)
    db_user = models.User(
        username=user_data.username,
        password_hash=hashed_password,
        role=user_data.role,
        full_name=user_data.full_name
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    # Create specific profile
    if user_data.role == "CUSTOMER":
        db_customer = models.Customer(
            user_id=db_user.id,
            phone=user_data.phone,
            address=user_data.address,
            latitude=user_data.latitude,
            longitude=user_data.longitude
        )
        db.add(db_customer)
    elif user_data.role == "DRIVER":
        db_driver = models.Driver(
            user_id=db_user.id,
            license_number=user_data.license_number,
            status="Offline",
            warning_count=0,
            penalty_hours=0
        )
        db.add(db_driver)
    
    db.commit()
    db.refresh(db_user)
    return db_user

@router.post("/login", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == form_data.username).first()
    if not user or not auth_utils.verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = auth_utils.create_access_token(
        data={"sub": user.username, "role": user.role}
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me", response_model=schemas.UserResponse)
def get_current_user_profile(current_user: models.User = Depends(auth_utils.get_current_user)):
    return current_user
