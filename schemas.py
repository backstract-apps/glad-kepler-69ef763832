from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class AuthUsers(BaseModel):
    email: str
    password: str
    is_verified: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadAuthUsers(BaseModel):
    email: str
    password: str
    is_verified: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class EmailLogs(BaseModel):
    user_id: int
    email_type: str
    status: str
    created_at_dt: Optional[Any]=None


class ReadEmailLogs(BaseModel):
    user_id: int
    email_type: str
    status: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Referrals(BaseModel):
    referrer_user_id: int
    referred_user_id: int
    created_at_dt: Optional[Any]=None


class ReadReferrals(BaseModel):
    referrer_user_id: int
    referred_user_id: int
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class WaitlistEntries(BaseModel):
    user_id: int
    referral_count: Optional[Union[int, float]]=None
    queue_position: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadWaitlistEntries(BaseModel):
    user_id: int
    referral_count: Optional[Union[int, float]]=None
    queue_position: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostEmailLogs(BaseModel):
    user_id: Union[int, float] = Field(...)
    email_type: str = Field(..., max_length=255)
    status: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutEmailLogsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    email_type: str = Field(..., max_length=255)
    status: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostWaitlistEntries(BaseModel):
    user_id: Union[int, float] = Field(...)
    referral_count: Optional[Union[int, float]]=None
    queue_position: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutWaitlistEntriesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    referral_count: Optional[Union[int, float]]=None
    queue_position: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostReferrals(BaseModel):
    referrer_user_id: Union[int, float] = Field(...)
    referred_user_id: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutReferralsId(BaseModel):
    id: str = Field(..., max_length=100)
    referrer_user_id: Union[int, float] = Field(...)
    referred_user_id: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostAuthUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    is_verified: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAuthUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    is_verified: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetEmailLogsIdQueryParams(BaseModel):
    """Query parameter validation for get_email_logs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteEmailLogsIdQueryParams(BaseModel):
    """Query parameter validation for delete_email_logs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetWaitlistEntriesIdQueryParams(BaseModel):
    """Query parameter validation for get_waitlist_entries_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteWaitlistEntriesIdQueryParams(BaseModel):
    """Query parameter validation for delete_waitlist_entries_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetReferralsIdQueryParams(BaseModel):
    """Query parameter validation for get_referrals_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAuthUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_auth_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteReferralsIdQueryParams(BaseModel):
    """Query parameter validation for delete_referrals_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAuthUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_auth_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
