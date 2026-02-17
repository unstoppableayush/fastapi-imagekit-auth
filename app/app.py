from fastapi import FastAPI, HTTPException , File , UploadFile, Form, Depends
from app.schemas import PostCreate, PostResponse, UserCreate, UserRead, UserUpdate
from app.db import Post, create_db_and_tables,get_async_session
from sqlalchemy.ext.asyncio import AsyncSession
from contextlib import asynccontextmanager
from sqlalchemy import select
from app.images import upload_image_to_imagekit, imagekit, URL_ENDPOINT
import shutil
import os
import uuid
import tempfile
from app.users import auth_backend, fastapi_users, current_user, current_active_user, User

@asynccontextmanager
async def lifespane(app: FastAPI):
    await create_db_and_tables()
    yield

# create a FastAPI instance and pass the lifespan function to it
# the lifespan function will be called when the application starts and it will create the database and tables before the application starts accepting requests
app = FastAPI(lifespan=lifespane)

# include the authentication router provided by fastapi_users 
# and set the prefix to /auth/jwt 
# and the tags to ["auth"]  for better documentation in the OpenAPI schema
app.include_router(
    fastapi_users.get_auth_router(auth_backend),
    prefix="/auth/jwt",
    tags=["auth"]
)

# include the registration router provided by fastapi_users and set the prefix to /auth 
app.include_router(
    fastapi_users.get_register_router(UserRead, UserCreate),
    prefix="/auth",
    tags=["auth"]
)

# include the reset password router provided by fastapi_users and set the prefix to /auth
app.include_router(
    fastapi_users.get_reset_password_router(),
    prefix="/auth",
    tags=["auth"]
)

# include the verify router provided by fastapi_users and set the prefix to /auth
app.include_router(
    fastapi_users.get_verify_router(UserRead),
    prefix="/auth",
    tags=["auth"]
)

# include the user router provided by fastapi_users and set the prefix to /users 
# and the tags to ["users"] for better documentation in the OpenAPI schema
app.include_router(
    fastapi_users.get_users_router(UserRead, UserUpdate),
    prefix="/users",
    tags=["users"]
)


@app.post("/upload")
async def upload_file(
    file : UploadFile = File(...), # File(..) means that the file parameter is required and it should be of type UploadFile
    caption: str = Form(...), # Form(...) means that the caption parameter is required and it should be of type str
    user: User = Depends(current_active_user), # To protect this endpoint and allow only authenticated users to access it, we can use the Depends function from FastAPI and pass the current_active_user dependency which will return the currently authenticated user if the user is active, otherwise it will raise an HTTPException with status code 401
    session : AsyncSession = Depends(get_async_session) # Depends(get_async_session) means that the session parameter is required and it should be of type AsyncSession and it will be provided by the get_async_session function
):
    try:
        content = await file.read() # read the content of the file
        
        upload_result = imagekit.files.upload(
            file=content,
            file_name=file.filename,
            folder="/posts",
            tags=["fastapi", "upload"]
        )

        print(str(upload_result))

        post = Post(
            user_id = user.id,
            caption=caption,
            url=upload_result.url,
            file_type=file.content_type,
            file_name=upload_result.name
        )
        session.add(post) # add the post to the session
        await session.commit() # commit the session to save the post to the database
        await session.refresh(post) # refresh the post to get the id of the post

        return post
        
    except Exception as e:
        print(str(e))
        raise HTTPException(status_code=500, detail=f"An error occurred while uploading the file: {e}")


@app.get("/posts")
async def get_feed(
    session : AsyncSession = Depends(get_async_session), # Depends(get_async_session) means that the session parameter is required and it should be of type AsyncSession and it will be provided by the get_async_session function
    user : User = Depends(current_active_user) 
):
    result = await session.execute(select(Post).order_by(Post.created_at.desc())) # execute the select statement to get all the posts from the database and order them by created_at in descending order
    # posts = [row[0] for row in result.all()] #
    posts = result.scalars().all() # get the list of posts from the result

    posts_data = []
    for post in posts:
        posts_data.append({
            "id": post.id,
            "user_id": str(post.user_id),
            "caption": post.caption,
            "url": post.url,
            "file_type": post.file_type,
            "file_name": post.file_name,
            "created_at": post.created_at.isoformat(),
            "is_owner": post.user_id == user.id,
            "email": post.user.email
        })
    
    return {"posts": posts_data}

@app.delete("/posts/{post_id}")
async def delete_post(post_id:str, session: AsyncSession = Depends(get_async_session), user: User = Depends(current_active_user)):
    try:

        post_uuid = uuid.UUID(post_id) # convert the post_id from string to UUID

        result = await session.execute(select(Post).where(Post.id == post_uuid)) 
        post = result.scalar_one_or_none() # get the post from the database

        if not post: # if the post is not found, raise a 404 error
            raise HTTPException(status_code=404, detail="Post not found")
        
        if post.user_id != user.id: # if the user is not the owner of the post, raise a 403 error
            raise HTTPException(status_code=403, detail="You are not authorized to delete this post")
        
        await session.delete(post) # delete the post from the database
        await session.commit() # commit the session to save the changes to the database

        return {"sucess": True ,"message": "Post deleted successfully"}
    
    except Exception as e:
        print(str(e))
        raise HTTPException(status_code=500, detail=f"An error occurred while deleting the post: {e}")
    






















# text_posts = {
#     1: {"title":"New Post", "content":"This is my new post"},
#     2: {"title":"Another Post", "content":"This is another post"},
#     3: {"title":"Python Post", "content":"This is a post about Python"},
#     4: {"title":"FastAPI Post", "content":"This is a post about FastAPI"},
#     6: {"title":"Programming Post", "content":"This is a post about programming"},
#     7: {"title":"Web Development Post", "content":"This is a post about web development"},
#     8: {"title":"API Post", "content":"This is a post about APIs"},
#     9: {"title":"Backend Post", "content":"This is a post about backend development"},
# }

# @app.get("/hello-world")
# def hello_world():
#     return {"message": "Hello World"} # JSON - JavaScript Object Notation

# @app.get("/posts")
# def get_all_posts():
#     return text_posts

# # path parameters
# @app.get("/posts/{id}")
# def get_post_by_id(id: int):

#     # returing an exception
#     if id not in text_posts:
#         raise HTTPException(status_code=404, detail="Post not found")
    
#     return text_posts.get(id)

# # query parameters
# @app.get("/posts-by-length") 
# def post_by_length(limit: int) -> list[PostResponse]:
#     if limit:
#         return list(text_posts.values())[:limit]
#     return text_posts

# # post endpoint , -> PostCreate - Return type
# @app.post("/posts")
# def create_post(post: PostCreate) -> PostResponse:
#     new_post = {'title': post.title, 'content': post.content}
#     text_posts[len(text_posts) + 1] = new_post
#     return new_post

