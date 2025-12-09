import requests

headers = {
    'accept': 'application/json',
    'Authorization': 'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoiNGUyZGFlMzgxY2Y4MTFmMGIwNWMyMjY3OWIyZmEzMGIiLCJ1c2VyX25hbWUiOiIxNzYwMDc3NjYwNCIsInBob25lIjoiMTc2MDA3NzY2MDQiLCJvcGVuaWQiOiJvQmZCVzdHUmU3TWh0RDJ3aHJ1REJ4YWRjZUkwIiwiZXhwIjoxNzUwNjYyMzMyfQ.cvjSwnPBM6hichsWJ2C2eurmnRGe4hIVmKs2Io6piW8',
}

params = {
    'pageNum': '1',
    'pageSize': '10',
}

requests.get('http://localhost:9099/app/chat/ws/online', params=params, headers=headers).text