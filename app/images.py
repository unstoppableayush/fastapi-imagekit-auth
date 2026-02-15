from dotenv import load_dotenv
from imagekitio import AsyncImageKit, ImageKit
import os

load_dotenv() # Load environment variables from .env file

imagekit = ImageKit(
    private_key=os.environ.get("IMAGEKIT_PRIVATE_KEY")
)

URL_ENDPOINT = os.environ.get("IMAGEKIT_URL_ENDPOINT")

async def upload_image_to_imagekit(file_path: str, file_name: str) -> str:
    with open(file_path, "rb") as f:
        file_data = f.read()

    upload_response = await imagekit.upload_file(
        file=file_data,
        file_name=file_name,
        options={
            "folder": "/fast-api-tutorial"
        }
    )

    print(str(upload_response))

    return upload_response.response_metadata.raw.get("url")
