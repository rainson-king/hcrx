import asyncio
import os

import httpx

async def ocr_image(file_path:str):
    url = os.getenv("OCR_SERVICE_URL","https://ragflow.dev.22ies.com/v1/ocr/upload")
    with open(file_path, mode='rb') as file:
        async with httpx.AsyncClient() as client:
            payload = {}
            files = [('file', file)]
            response=await client.post( url, data=payload, timeout=300,files= files)
            return response.json()

if __name__ == '__main__':
    asyncio.run(ocr_image('./../../a.png'))