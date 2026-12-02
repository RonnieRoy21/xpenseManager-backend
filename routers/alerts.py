from fastapi import APIRouter, HTTPException
from exceptions.handler import get_error_type
from dependency.all_dependencies import verified, db
from models.alert_settings import AlertSettingsUpdateModel
from models.devices import DeviceRegistrationRequest

alerts_router = APIRouter(prefix="/alerts")


# health check
@alerts_router.get("/health")
def health_check():
    return {"status": "OK"}


# get notification settings
@alerts_router.get("/settings")
def get_notification_settings(v: verified, db: db):
    try:
        return db.getAlertSettings(user_id=v.user_id)
    except Exception as e:
        err = get_error_type(e=e)
        raise HTTPException(detail=err["message"], status_code=int(err["status"]))


# update notification settings
@alerts_router.put("/settings")
def set_notification_schedule(
    v: verified, db: db, settings: AlertSettingsUpdateModel
):
    try:
        return db.saveAlertSettings(user_id=v.user_id, settings=settings)
    except Exception as e:
        err = get_error_type(e=e)
        raise HTTPException(detail=err["message"], status_code=int(err["status"]))


# get registered devices
@alerts_router.get("/devices")
def get_registered_devices(v: verified, db: db):
    try:
        return db.getAllDevices(user_id=v.user_id)
    except Exception as e:
        err = get_error_type(e=e)
        raise HTTPException(detail=err["message"], status_code=int(err["status"]))


# register a phone for push notifications
@alerts_router.put("/devices/register")
def register_phone(v: verified, db: db, device: DeviceRegistrationRequest):
    try:
        return db.registerDevice(user_id=v.user_id, device=device)
    except Exception as e:
        err = get_error_type(e=e)
        raise HTTPException(detail=err["message"], status_code=int(err["status"]))


# unregister a device
@alerts_router.delete("/devices/delete/{token}")
def unregister_device(v: verified, db: db, token: str):
    try:
        return db.unregisterDevice(user_id=v.user_id, push_token=token)
    except Exception as e:
        err = get_error_type(e=e)
        raise HTTPException(detail=err["message"], status_code=int(err["status"]))
