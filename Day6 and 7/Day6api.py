import mysql.connector
from dotenv import dotenv_values
from fastapi import FastAPI,HTTPException,Depends
from pydantic import BaseModel,Field
from decimal import Decimal
from pathlib import Path
from typing import Annotated

#load the environment variables from .env file
env_file = Path(__file__).resolve().with_name(".env")
if not env_file.is_file():
    raise SystemExit(f".env file is not found at {env_file}")
config = dotenv_values(env_file)
required = ("DB_USER","DB_PASSWORD","DB_NAME")
missing = [key for key in required if not config.get(key)]
if missing:
    raise SystemExit(f"Missing or empty settings in .env:\
                     {', '.join(missing)}")
app = FastAPI(title="E-Commerce Product API - MYSQL")
class ProductInput(BaseModel):
    model_config = {'extra':'forbid'}
    name:str | None = Field(default=None,min_length=2,max_length=50)
    price:Decimal |None = Field(default=None,gt=0,max_digits=10,decimal_places=2)
    stock:int |None = Field(default=None,ge=0)
class Product(ProductInput):
    id:int
def get_db():
    with mysql.connector.connect(
        host = config.get("DB_HOST"),
        port = int(config.get("DB_PORT")),
        user = config["DB_USER"],
        password = config["DB_PASSWORD"],
        database = config["DB_NAME"],
    ) as connection:
        yield connection
Database = Annotated[mysql.connector.MySQLConnection,Depends(get_db)]
print(Database)
@app.get("/")
def home():
    return {'message':"welcome to E-Commerce MYSQL API"}

@app.get('/products',response_model=list[Product])
def list_products(db:Database):
    with db.cursor(dictionary=True)as cursor:
        cursor.execute("select id,name,price,stock from products order by id")
        return cursor.fetchall()

@app.post('/products',response_model=Product,status_code=201)
def create_product(data:ProductInput,db:Database):
    try:
        with db.cursor() as cursor:
            cursor.execute("INSERT INTO PRODUCTS(NAME,PRICE,STOCK) VALUES (%s,%s,%s)",
                           (data.name,data.price,data.stock))
            Product_id = cursor.lastrowid
        db.commit()
    except mysql.connector.Error:
        db.rollback()
        raise
    return Product(id=Product_id,**data.model_dump())

#put ,patch,delete methods
def save_product(product_id: int ,changes: dict,db:Database) -> Product:
    try:
        with db.cursor(dictionary=True, buffered=True) as cursor:
            cursor.execute(
                """SELECT id,name,price,stock FROM products WHERE id=%s for update""",
                (product_id,)
            )
            current = cursor.fetchone()
            if current is None:
                raise HTTPException(status_code=404, detail="Product not found")
            updated = Product.model_validate({**current, **changes})
            cursor.execute(
                """UPDATE products SET name=%s, price=%s, stock=%s WHERE id=%s""",
                (updated.name, updated.price, updated.stock, product_id)
            )
        db.commit()
        return updated
    except (mysql.connector.Error, HTTPException):
        db.rollback()
        raise
@app.put("/products/{product_id}")
def replace_product(product_id: int, data: ProductInput, db: Database):
    return save_product(product_id, data.model_dump(), db)

@app.patch("/products/{product_id}",response_model=ProductInput)
def update_product(product_id:int,data:ProductInput,db:Database):
    changes = data.model_dump(exclude_unset=True)
    print(changes)
    if not changes:
        raise HTTPException(status_code=422,detail="Send at least one field")
    if any(value is None for value in changes.values()):
        raise HTTPException(
            status_code=422,
            detail="Omit fields which you want to keep. Updated fields cannot be None"
        )
    return save_product(product_id,changes,db)

@app.delete("/products/{product_id}")
def delete_product(product_id: int, db: Database):
    try:
        with db.cursor() as cursor:
            cursor.execute(
                "DELETE FROM products WHERE id=%s",
                (product_id,)
            )
            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="Product not found")
        db.commit()
    except (mysql.connector.Error, HTTPException):
        db.rollback()
        raise
    return {"message": f"Product {product_id} deleted successfully."}



if __name__ =="__main__":
    import uvicorn
    uvicorn.run(app,port=8003)