#product search , sorting, filtering and pagination
#search by name q=mouse when searching for products names mouse

from fastapi import FastAPI,HTTPException,status,Query
from pydantic import BaseModel,Field
from typing import Annotated,Literal
from itertools import count

app = FastAPI(title="E-Commerce API")

class ProductInput(BaseModel):
    """products input"""
    name:str = Field(min_length=2,max_length=100)
    price:float = Field(gt=0)
    stock:int = Field(ge=0)

class Product(ProductInput):
    id:int

products:dict[int,Product] = {}
Product_ids = count(1)

@app.get('/')
def home():
    return {"message":"Welcome to E-Commerce API"}

@app.get('/Products')
def list_products(
    q : Annotated[str | None,Query(min_length=2)]=None,
    max_price : Annotated[float | None, Query(ge=0)]=None,
    in_stock:bool | None=None,
    sort:Literal["price_asc","price_desc"] | None = None,
    page: Annotated[int,Query(ge=1)]=1,
    page_size:Annotated[int, Query(ge=1,le=10)]=10,
):
    results = list(products.values())
    if q is not None:
        search = q.casefold()
        results = [
            product for product in results
            if search in product.name.casefold()
        ]
    if max_price is not None:
        results = [
            Product for product in results
            if product.price <= max_price
        ]
    if in_stock is not None:
        results=[
            Product for product in results
            if (product.stock > 0)==in_stock
        ]
    if sort is not None:
        results.sort(
            key=lambda product:product.price,
            reverse=sort=="price_desc"
        )
    start = (page - 1)* page_size
    return results[start:start + page_size]

@app.get('/products/{product_id}',response_model=Product)
def get_products(product_id:int):
    product = products.get(product_id)
    if product is None:
        raise HTTPException(status_code=404,
                            detail="Product not found")
    return product
@app.post('/products',response_model=Product,
          status_code=status.HTTP_201_CREATED)
def create_product(data:ProductInput):
    product = product(id=next(Product_ids),**data.model_dump())
    products[product.id] = product
    return product
@app.put("/products/{product_id}",response_model=Product)
def replace_product(product_id:int,data:ProductInput):
    if product_id not in products:
        raise HTTPException(status_code=404,
                            detail="Product not found")
    product = Product(id = product_id,**data.model_dump())
    products[product_id] = product
    return product
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app,port=8003)

    
