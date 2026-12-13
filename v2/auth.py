import hashlib

from fastapi import HTTPException, Request, Security
from fastapi.security import APIKeyHeader

from db import db

# Leest de API_KEY header en zorgt voor de "Authorize" knop in Swagger
# zo kan je zonder moeite de resource testen en tegelijkertijd niet handmatig een key invoeren
api_key_header = APIKeyHeader(name="API_KEY", auto_error=False)


# zelfde als get_user() in providers/auth_provider.py van v1.
# In mongo staat niet de api key zelf maar een sha256 hash ervan.
def get_user(api_key):
    if api_key is None:
        return None
    api_key_hash = hashlib.sha256(api_key.encode()).hexdigest()
    return db["api_users"].find_one({"api_key_hash": api_key_hash}, {"_id": 0})


# Zelfde als has_access() in v1
def has_access(user, resource, method):
    access = user["endpoint_access"]
    if resource not in access:
        return False
    return access[resource].get(method, False)


# Zet dit op een router, dan doet elke route dezelfde check als v1
# geen of foute API_KEY == 401, geen rechten op deze resource == 403
def check_api_key(request: Request, api_key: str = Security(api_key_header)):
    user = get_user(api_key)
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")

    resource = request.url.path.split("/")[2]
    if not has_access(user, resource, request.method.lower()):
        raise HTTPException(status_code=403, detail="Forbidden")
