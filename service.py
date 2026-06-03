from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_email_logs(
    request: Request,
    db: Session,
):

    query = db.query(models.EmailLogs)

    email_logs_all = query.all()
    email_logs_all = (
        [new_data.to_dict() for new_data in email_logs_all]
        if email_logs_all
        else email_logs_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"email_logs_all": email_logs_all},
    }
    return res


async def get_email_logs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.EmailLogs)
    query = query.filter(and_(models.EmailLogs.id == id))

    email_logs_one = query.first()

    email_logs_one = (
        (
            email_logs_one.to_dict()
            if hasattr(email_logs_one, "to_dict")
            else vars(email_logs_one)
        )
        if email_logs_one
        else email_logs_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"email_logs_one": email_logs_one},
    }
    return res


async def post_email_logs(
    request: Request,
    db: Session,
    raw_data: schemas.PostEmailLogs,
):
    user_id: Union[int, float] = raw_data.user_id
    email_type: str = raw_data.email_type
    status: str = raw_data.status
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "status": status,
        "user_id": user_id,
        "email_type": email_type,
        "created_at_dt": created_at_dt,
    }
    new_email_logs = models.EmailLogs(**record_to_be_added)
    db.add(new_email_logs)
    db.commit()
    db.refresh(new_email_logs)
    email_logs_inserted_record = new_email_logs.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"email_logs_inserted_record": email_logs_inserted_record},
    }
    return res


async def put_email_logs_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutEmailLogsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    email_type: str = raw_data.email_type
    status: str = raw_data.status
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.EmailLogs)
    query = query.filter(and_(models.EmailLogs.id == id))
    email_logs_edited_record = query.first()

    if email_logs_edited_record:
        for key, value in {
            "id": id,
            "status": status,
            "user_id": user_id,
            "email_type": email_type,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(email_logs_edited_record, key, value)

        db.commit()

        db.refresh(email_logs_edited_record)

        email_logs_edited_record = (
            email_logs_edited_record.to_dict()
            if hasattr(email_logs_edited_record, "to_dict")
            else vars(email_logs_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"email_logs_edited_record": email_logs_edited_record},
    }
    return res


async def delete_email_logs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.EmailLogs)
    query = query.filter(and_(models.EmailLogs.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        email_logs_deleted = record_to_delete.to_dict()
    else:
        email_logs_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"email_logs_deleted": email_logs_deleted},
    }
    return res


async def get_waitlist_entries(
    request: Request,
    db: Session,
):

    query = db.query(models.WaitlistEntries)

    waitlist_entries_all = query.all()
    waitlist_entries_all = (
        [new_data.to_dict() for new_data in waitlist_entries_all]
        if waitlist_entries_all
        else waitlist_entries_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"waitlist_entries_all": waitlist_entries_all},
    }
    return res


async def get_waitlist_entries_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.WaitlistEntries)
    query = query.filter(and_(models.WaitlistEntries.id == id))

    waitlist_entries_one = query.first()

    waitlist_entries_one = (
        (
            waitlist_entries_one.to_dict()
            if hasattr(waitlist_entries_one, "to_dict")
            else vars(waitlist_entries_one)
        )
        if waitlist_entries_one
        else waitlist_entries_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"waitlist_entries_one": waitlist_entries_one},
    }
    return res


async def post_waitlist_entries(
    request: Request,
    db: Session,
    raw_data: schemas.PostWaitlistEntries,
):
    user_id: Union[int, float] = raw_data.user_id
    referral_count: Union[int, float] = raw_data.referral_count
    queue_position: Union[int, float] = raw_data.queue_position
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "created_at_dt": created_at_dt,
        "queue_position": queue_position,
        "referral_count": referral_count,
    }
    new_waitlist_entries = models.WaitlistEntries(**record_to_be_added)
    db.add(new_waitlist_entries)
    db.commit()
    db.refresh(new_waitlist_entries)
    waitlist_entries_inserted_record = new_waitlist_entries.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"waitlist_entries_inserted_record": waitlist_entries_inserted_record},
    }
    return res


async def put_waitlist_entries_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutWaitlistEntriesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    referral_count: Union[int, float] = raw_data.referral_count
    queue_position: Union[int, float] = raw_data.queue_position
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.WaitlistEntries)
    query = query.filter(and_(models.WaitlistEntries.id == id))
    waitlist_entries_edited_record = query.first()

    if waitlist_entries_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "created_at_dt": created_at_dt,
            "queue_position": queue_position,
            "referral_count": referral_count,
        }.items():
            setattr(waitlist_entries_edited_record, key, value)

        db.commit()

        db.refresh(waitlist_entries_edited_record)

        waitlist_entries_edited_record = (
            waitlist_entries_edited_record.to_dict()
            if hasattr(waitlist_entries_edited_record, "to_dict")
            else vars(waitlist_entries_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"waitlist_entries_edited_record": waitlist_entries_edited_record},
    }
    return res


async def delete_waitlist_entries_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.WaitlistEntries)
    query = query.filter(and_(models.WaitlistEntries.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        waitlist_entries_deleted = record_to_delete.to_dict()
    else:
        waitlist_entries_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"waitlist_entries_deleted": waitlist_entries_deleted},
    }
    return res


async def get_referrals(
    request: Request,
    db: Session,
):

    query = db.query(models.Referrals)

    referrals_all = query.all()
    referrals_all = (
        [new_data.to_dict() for new_data in referrals_all]
        if referrals_all
        else referrals_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"referrals_all": referrals_all},
    }
    return res


async def get_referrals_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Referrals)
    query = query.filter(and_(models.Referrals.id == id))

    referrals_one = query.first()

    referrals_one = (
        (
            referrals_one.to_dict()
            if hasattr(referrals_one, "to_dict")
            else vars(referrals_one)
        )
        if referrals_one
        else referrals_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"referrals_one": referrals_one},
    }
    return res


async def post_referrals(
    request: Request,
    db: Session,
    raw_data: schemas.PostReferrals,
):
    referrer_user_id: Union[int, float] = raw_data.referrer_user_id
    referred_user_id: Union[int, float] = raw_data.referred_user_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "created_at_dt": created_at_dt,
        "referred_user_id": referred_user_id,
        "referrer_user_id": referrer_user_id,
    }
    new_referrals = models.Referrals(**record_to_be_added)
    db.add(new_referrals)
    db.commit()
    db.refresh(new_referrals)
    referrals_inserted_record = new_referrals.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"referrals_inserted_record": referrals_inserted_record},
    }
    return res


async def put_referrals_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutReferralsId,
):
    id: str = raw_data.id
    referrer_user_id: Union[int, float] = raw_data.referrer_user_id
    referred_user_id: Union[int, float] = raw_data.referred_user_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Referrals)
    query = query.filter(and_(models.Referrals.id == id))
    referrals_edited_record = query.first()

    if referrals_edited_record:
        for key, value in {
            "id": id,
            "created_at_dt": created_at_dt,
            "referred_user_id": referred_user_id,
            "referrer_user_id": referrer_user_id,
        }.items():
            setattr(referrals_edited_record, key, value)

        db.commit()

        db.refresh(referrals_edited_record)

        referrals_edited_record = (
            referrals_edited_record.to_dict()
            if hasattr(referrals_edited_record, "to_dict")
            else vars(referrals_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"referrals_edited_record": referrals_edited_record},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_auth_users(
    request: Request,
    db: Session,
):

    query = db.query(models.AuthUsers)

    auth_users_all = query.all()
    auth_users_all = (
        [new_data.to_dict() for new_data in auth_users_all]
        if auth_users_all
        else auth_users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"auth_users_all": auth_users_all},
    }
    return res


async def get_auth_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AuthUsers)
    query = query.filter(and_(models.AuthUsers.id == id))

    auth_users_one = query.first()

    auth_users_one = (
        (
            auth_users_one.to_dict()
            if hasattr(auth_users_one, "to_dict")
            else vars(auth_users_one)
        )
        if auth_users_one
        else auth_users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"auth_users_one": auth_users_one},
    }
    return res


async def post_auth_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostAuthUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    is_verified: Union[int, float] = raw_data.is_verified
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "is_verified": is_verified,
        "created_at_dt": created_at_dt,
    }
    new_auth_users = models.AuthUsers(**record_to_be_added)
    db.add(new_auth_users)
    db.commit()
    db.refresh(new_auth_users)
    auth_users_inserted_record = new_auth_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"auth_users_inserted_record": auth_users_inserted_record},
    }
    return res


async def put_auth_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAuthUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    is_verified: Union[int, float] = raw_data.is_verified
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.AuthUsers)
    query = query.filter(and_(models.AuthUsers.id == id))
    auth_users_edited_record = query.first()

    if auth_users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "is_verified": is_verified,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(auth_users_edited_record, key, value)

        db.commit()

        db.refresh(auth_users_edited_record)

        auth_users_edited_record = (
            auth_users_edited_record.to_dict()
            if hasattr(auth_users_edited_record, "to_dict")
            else vars(auth_users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"auth_users_edited_record": auth_users_edited_record},
    }
    return res


async def delete_referrals_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Referrals)
    query = query.filter(and_(models.Referrals.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        referrals_deleted = record_to_delete.to_dict()
    else:
        referrals_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"referrals_deleted": referrals_deleted},
    }
    return res


async def delete_auth_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AuthUsers)
    query = query.filter(and_(models.AuthUsers.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        auth_users_deleted = record_to_delete.to_dict()
    else:
        auth_users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"auth_users_deleted": auth_users_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """N-o8QGz0ZrzH_zphOAUIpC_FKBsUOsV79Cm0jRAbuJQ="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """N-o8QGz0ZrzH_zphOAUIpC_FKBsUOsV79Cm0jRAbuJQ="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJzaGl2YW0uc3JpdmFzdGF2YSswMDAwMDAwMkBub3Zvc3RhY2suY29tIiwgInVzZXJfaWQiOiAiY2M2OTZhOTZiYTI2NGEyNzhkMTAwZDFiNGM2M2Q5OWIiLCAib3JnX2lkIjogIk5BIiwgInN0YXRlIjogInNpZ251cCIsICJyb2xlX25hbWUiOiAiTkEiLCAicm9sZV9pZCI6ICJOQSIsICJwbGFuX2lkIjogIjExMyIsICJhY2NvdW50X3ZlcmlmaWVkIjogIjEiLCAiYWNjb3VudF9zdGF0dXMiOiAiMCIsICJ1c2VyX25hbWUiOiAiY2M2OTZhOTZiYTI2NGEyNzhkMTAwZDFiNGM2M2Q5OWIiLCAic2lnbnVwX3F1ZXN0aW9uIjogMywgInRva2VuX2xpbWl0IjogbnVsbCwgInRva2VuX3R5cGUiOiAiYWNjZXNzIiwgImV4cCI6IDE3ODEwNzQwMDAsICJleHBpcnlfdGltZSI6IDE3ODEwNzQwMDB9W71tv_dMqP38785q5uGCiwmadeffStASRtQsjOODwB7VJyDjAJO0kNAhuovkDCV8ZL7H9NG8u88bsQj9MGgYCw",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://api-release.beemerbenzbentley.site/sigma/api/v1/sso/auth/google/login?collection_id=coll_aaeb9382c2684945a9abc96fb00e2905",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """N-o8QGz0ZrzH_zphOAUIpC_FKBsUOsV79Cm0jRAbuJQ=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
