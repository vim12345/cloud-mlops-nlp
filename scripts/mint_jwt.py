#!/usr/bin/env python3
import os
from app.auth import mint_demo_token

if __name__ == "__main__":
    sub = os.getenv("SUB", "demo-user")
    exp = int(os.getenv("EXP", "3600"))
    token = mint_demo_token(sub=sub, expires_in_seconds=exp)
    print(token)
