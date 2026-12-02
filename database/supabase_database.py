from datetime import date, datetime, timedelta, timezone
import uuid

from pydantic import ValidationError

from config.supabase_config import createDatabaseClient
from supabase import SupabaseException
from supabase_auth import AuthResponse, Session, UserResponse
from fastapi import UploadFile


from models.budgets import BudgetsModel
from models.categories import CategoriesModel
from models.alert_settings import AlertSettingsModel, AlertSettingsUpdateModel
from models.devices import DeviceRegistrationRequest, DevicesModel
from models.goals import GoalsModel
from models.mpesa_drafts import MpesaDraftModel
from models.profiles import ProfilesModel
from models.recurring_rules import RecurringRulesModel
from models.transactions import TransactionModel

class SupabaseDatabase:

    def __init__(self) -> None:
        self.client = createDatabaseClient()

    # _________________________________PROFILES_________________________________________________

    # create user
    def signUpUSer(
        self,
        passwd: str,
        email: str,
        name: str | None,
        currency: str = "KES",
        timezone: str = "Africa/Nairobi",
    ) -> ProfilesModel | None:
        try:
            res: AuthResponse = self.client.auth.sign_up(
                {
                    "email": email,
                    "password": passwd,
                }
            )
            if res.user:
                usr = res.user
                prof = (
                    self.client.from_("profiles")
                    .insert(
                        {
                            "user_id": usr.id,
                            "name": name,
                            "currency": currency,
                            "timezone": timezone,
                            "email": usr.email,
                        }
                    )
                    .select("*")
                    .single()
                    .execute()
                )
                return ProfilesModel.model_validate(prof.data)
            raise Exception("Sign up failed")
        except (
            SupabaseException,
            ValidationError,
            TypeError,
            ValueError,
            Exception,
        ) as e:
            raise

    def loginUser(self, email: str, passwd: str):
        try:
            res: AuthResponse = self.client.auth.sign_in_with_password(
                {"email": email, "password": passwd}
            )
            profile = self.getUser(res.session.access_token)
            return {"token": res.session.access_token, "user": profile}
        except (SupabaseException, ValidationError, TypeError, ValueError, Exception):
            raise

    # retrieve user
    def getUser(self, access_token: str) -> ProfilesModel | None:
        try:
            res: UserResponse | None = self.client.auth.get_user(access_token)
            if not res:
                raise None
            user_profile = (
                self.client.from_("profiles")
                .select("*")
                .eq("user_id", res.user.id)
                .single()
                .execute()
            )
            return ProfilesModel.model_validate(user_profile.data)
        except (
            SupabaseException,
            ValidationError,
            TypeError,
            ValueError,
        ):
            raise

    # ___________________________________________ALERTS__________________________________________

    def getAlertSettings(self, user_id: uuid.UUID) -> AlertSettingsModel:
        response = (
            self.client.from_("alert_settings")
            .select("*")
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )
        if not response.data:
            return AlertSettingsModel(
                user_id=user_id,
                bill_reminders_enabled=True,
                budget_thresholds=[80, 100],
            )
        return AlertSettingsModel.model_validate(response.data[0])

    def saveAlertSettings(
        self, user_id: uuid.UUID, settings: AlertSettingsUpdateModel
    ) -> AlertSettingsModel:
        payload = {
            "user_id": str(user_id),
            "bill_reminders_enabled": settings.bill_reminders_enabled,
            "budget_thresholds": settings.budget_thresholds,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        response = (
            self.client.from_("alert_settings")
            .upsert(payload, on_conflict="user_id")
            .select("*")
            .single()
            .execute()
        )
        if not response.data:
            raise ValueError("The notification settings could not be saved.")
        return AlertSettingsModel.model_validate(response.data)

    def getAllDevices(self, user_id: uuid.UUID) -> list[DevicesModel]:
        response = (
            self.client.from_("devices")
            .select("*")
            .eq("user_id", user_id)
            .execute()
        )
        return [DevicesModel.model_validate(device) for device in response.data or []]

    def registerDevice(
        self, user_id: uuid.UUID, device: DeviceRegistrationRequest
    ) -> DevicesModel:
        existing = (
            self.client.from_("devices")
            .select("*")
            .eq("push_token", device.push_token)
            .limit(1)
            .execute()
            .data
        )
        if existing and str(existing[0]["user_id"]) != str(user_id):
            raise ValueError("This push token is registered to another account.")

        payload = {
            "user_id": str(user_id),
            "push_token": device.push_token,
            "platform": device.platform,
            "last_seen_at": datetime.now(timezone.utc).isoformat(),
        }
        query = self.client.from_("devices")
        if existing:
            response = (
                query.update({"platform": device.platform, "last_seen_at": payload["last_seen_at"]})
                .eq("user_id", user_id)
                .eq("push_token", device.push_token)
                .select("*")
                .single()
                .execute()
            )
        else:
            response = query.insert(payload).select("*").single().execute()
        if not response.data:
            raise ValueError("The device could not be registered.")
        return DevicesModel.model_validate(response.data)

    def unregisterDevice(self, user_id: uuid.UUID, push_token: str) -> str:
        response = (
            self.client.from_("devices")
            .delete()
            .eq("user_id", user_id)
            .eq("push_token", push_token)
            .select("id")
            .execute()
        )
        if not response.data:
            return "No matching device was registered."
        return "Device unregistered."

    # ___________________________________________TRANSACTIONS_________________________________

    # add transaction
    def addTransaction(self, t: TransactionModel):
        try:
            (
                self.client.from_("transactions")
                .insert(
                    TransactionModel.model_dump(
                        t, exclude_none=True, exclude={"id", "deleted_at"}
                    )
                )
                .eq("user_id", t.user_id)
                .execute()
            )

            return t
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # get all transactions
    def getAllTransactions(self, user_id: uuid.UUID) -> list[TransactionModel] | None:
        try:
            res: list = (
                self.client.from_("transactions")
                .select("*")
                .eq("user_id", user_id)
                .execute()
                .data
            )
            return [TransactionModel.model_validate(t) for t in res]
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # fetch one transaction
    def getsingleTransaction(
        self, t_id: int, user_id: uuid.UUID
    ) -> TransactionModel | None:
        try:
            res = (
                self.client.from_("transactions")
                .select("*")
                .eq("user_id", user_id)
                .eq("id", t_id)
                .single()
                .execute()
            )
            if not res:
                return None

            return TransactionModel.model_validate(res.data)
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # edit a transaction
    def editTransaction(
        self,
        t_id: int,
        c_id: int,
        user_id: uuid.UUID,
        amt: int | None,
        date: date | None,
        note: str | None,
        t_type: str | None,
    ) -> TransactionModel | None:
        try:
            payload = {}
            if amt and date and note and t_type and c_id:
                payload = {
                    "transaction_amount": amt,
                    "transaction_type": t_type,
                    "category_id": c_id,
                    "transaction_date": date,
                    "transaction_note": note,
                }
            elif amt and date and t_type and note:
                payload = {
                    "transaction_amount": amt,
                    "transaction_type": t_type,
                    "category_id": c_id,
                    "transaction_date": date,
                    "transaction_note": note,
                }
            elif amt and date and t_type:
                payload = {
                    "transaction_amount": amt,
                    "transaction_date": date,
                    "transaction_type": t_type,
                    "category_id": c_id,
                }
            elif amt and date:
                payload = {
                    "transaction_amount": amt,
                    "transaction_date": date,
                    "category_id": c_id,
                }
            elif amt:
                payload = {
                    "transaction_amount": amt,
                    "category_id": c_id,
                }

            res = (
                self.client.from_("transactions")
                .update(payload)
                .eq("id", t_id)
                .eq("user_id", user_id)
                .select("*")
                .single()
                .execute()
            )

            if not res.count:
                return None

            return TransactionModel.model_validate(res.data)
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # delete a transaction
    def deleteTransaction(self, t_id: int, user_id: uuid.UUID) -> str:
        try:
            (
                self.client.from_("transactions")
                .delete()
                .eq("id", t_id)
                .eq("user_id", user_id)
                .execute()
            )
        except Exception:
            raise

        try:
            (
                self.client.from_("mpesa_drafts")
                .delete()
                .eq("transaction_id", t_id)
                .eq("user_id", user_id)
                .execute()
            )
        except Exception:
            raise

        return "Transaction and linked M-Pesa draft(s) deleted"

    # ____________________________________________CATEGORIES_________________________________________

    # get all categories
    def getAllCategories(
        self,
        user_id: uuid.UUID,
    ) -> list[CategoriesModel] | None:
        try:
            res = self.client.from_("categories").select("*").execute().data
            if not res:
                return None
            return [CategoriesModel.model_validate(c) for c in res]
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except TypeError:
            raise

    # create custom categories
    def createCustomCategory(
        self,
        c: CategoriesModel,
    ) -> CategoriesModel | None:
        try:

            res = (
                self.client.from_("categories")
                .insert(
                    json=CategoriesModel.model_dump(
                        c, exclude_none=True, exclude={"id", "deleted_at"}
                    )
                )
                .select("*")
                .single()
                .execute()
            )
            return res.data
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # edit custom categories
    def editCategory(
        self,
        c_id: int,
        colour: str | None,
        icon: str | None,
        name: str | None,
        user_id: uuid.UUID,
    ) -> CategoriesModel | None:
        try:

            res = (
                self.client.from_("categories")
                .update(
                    {
                        "category_name": name,
                        "category_icon": icon,
                        "category_color": colour,
                    }
                )
                .eq("user_id", user_id)
                .eq("id", c_id)
                .select("*")
                .execute()
            )

            return res.data
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # delete custom category
    def deleteCategory(self, c_id: int, user_id: uuid.UUID) -> str:
        try:
            self.client.from_("categories").delete().eq("id", c_id).eq(
                "user_id", user_id
            ).execute()
            return "Category deleted"
        except (SupabaseException, ValidationError, ValueError, TypeError, Exception):
            raise

    # __________________________________________________________BUDGETS____________________________________________________________________

    # get all budgets
    def getAllBudgets(self, user_id: uuid.UUID) -> list[BudgetsModel] | None:
        try:
            response = (
                self.client.from_("budgets")
                .select("*")
                .eq("user_id", user_id)
                .execute()
            )
            if not response.data:
                return None

            return [BudgetsModel.model_validate(b) for b in response.data]
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # create new budget
    def createBudget(self, b: BudgetsModel) -> BudgetsModel | None:
        try:
            res = (
                self.client.from_("budgets")
                .insert(BudgetsModel.model_dump(b, exclude_none=True, exclude={"id"}))
                .select("*")
                .single()
                .execute()
            )

            return res.data
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # update existing budget
    def updateBudget(
        self, b_id: int | None, amount: int, c_id: int, user_id: uuid.UUID
    ) -> BudgetsModel | None:
        try:
            res = (
                self.client.from_("budgets")
                .update(
                    {
                        "limit_amount": amount,
                        "category_id": c_id,
                    }
                )
                .eq("id", b_id)
                .eq("user_id", user_id)
                .select("*")
                .execute()
            )

            return res.data

        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    def deleteBudget(self, user_id: uuid.UUID, b_id: int) -> str:
        try:
            res = (
                self.client.from_("budgets")
                .delete()
                .eq("user_id", user_id)
                .eq("id", b_id)
                .execute()
            )

            return "Budget deleted" if res.count else "Budget NOT deleted"
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # _____________________________________________GOALS___________________________________________________

    # create goal
    def createGoal(self, g: GoalsModel) -> GoalsModel | None:
        try:
            res = (
                self.client.from_("goals")
                .insert(GoalsModel.model_dump(g, exclude={"id"}))
                .select("*")
                .single()
                .execute()
            )

            return res.data
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # get all goals
    def getAllGoals(self, user_id: uuid.UUID) -> list[dict[str, object]] | None:
        try:
            res = (
                self.client.from_("goals").select("*").eq("user_id", user_id).execute()
            )
            if not res.data:
                return None

            goals = [GoalsModel.model_validate(item) for item in res.data]
            if any(goal.id is None for goal in goals):
                raise ValueError("The database returned a goal without an ID.")

            contributions = (
                self.client.from_("goal_contributions")
                .select("goal_id,amount,date")
                .eq("user_id", user_id)
                .execute()
            )
            saved_by_goal: dict[int, int] = {}
            recent_saved_by_goal: dict[int, int] = {}
            today = date.today()
            default_recent_cutoff = today - timedelta(days=29)
            recent_cutoff_by_goal: dict[int, date] = {}
            recent_period_days_by_goal: dict[int, int] = {}
            for goal in goals:
                goal_id = int(goal.id)
                created_date = goal.created_at.date()
                recent_cutoff_by_goal[goal_id] = max(default_recent_cutoff, created_date)
                recent_period_days_by_goal[goal_id] = min(
                    30, max(1, (today - created_date).days + 1)
                )
            for contribution in contributions.data or []:
                goal_id = int(contribution["goal_id"])
                amount = int(contribution["amount"])
                saved_by_goal[goal_id] = saved_by_goal.get(goal_id, 0) + amount
                contribution_date = date.fromisoformat(str(contribution["date"])[:10])
                recent_cutoff = recent_cutoff_by_goal.get(goal_id)
                if recent_cutoff and recent_cutoff <= contribution_date <= today:
                    recent_saved_by_goal[goal_id] = (
                        recent_saved_by_goal.get(goal_id, 0) + amount
                    )

            result: list[dict[str, object]] = []
            for goal in goals:
                goal_id = int(goal.id)
                result.append(
                    {
                        **goal.model_dump(),
                        "current_amount": saved_by_goal.get(goal_id, 0),
                        "recent_contribution_amount": recent_saved_by_goal.get(
                            goal_id, 0
                        ),
                        "recent_contribution_period_days": recent_period_days_by_goal[
                            goal_id
                        ],
                    }
                )
            return result
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # contribute money to a goal
    def contributeToGoal(
        self, g_id: int, amount: int, user_id: uuid.UUID, update_date: date
    ) -> dict[str, object] | None:
        try:
            res = (
                self.client.from_("goal_contributions")
                .insert(
                    {
                        "goal_id": g_id,
                        "amount": amount,
                        "user_id": user_id,
                        "date": update_date,
                    }
                )
                .select("*")
                .single()
                .execute()
            )
            if not res.data:
                return None

            return res.data
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # delete goal
    def deleteGoal(self, g_id: int, user_id: uuid.UUID) -> str:
        try:
            res = (
                self.client.from_("goals")
                .delete()
                .eq("id", g_id)
                .eq("user_id", user_id)
                .execute()
            )
            if not res.count:
                return "Goal NOT deleted"
            return "Goal deleted"
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # ______________________________________________MPESA_______________________________________________
    # save an mpesa draft
    def createDraft(self, d: MpesaDraftModel) -> dict[str, object] | None:
        try:
            res = (
                self.client.from_("mpesa_drafts")
                .insert(
                    MpesaDraftModel.model_dump(
                        d,
                        exclude={"id"},
                    )
                )
                .select("*")
                .single()
                .execute()
            )
            if not res.data:
                return None

            return res.data
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # retrieve drafts not confirmed
    def getAllDrafts(self, user_id: uuid.UUID) -> list[dict[str, object]] | None:
        try:
            res = (
                self.client.from_("mpesa_drafts")
                .select("*")
                .eq("user_id", user_id)
                .execute()
            )
            if not res.data:
                return None

            return res.data
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # confirm a pending draft
    def confirmPendingDraft(
        self, d_id: int, user_id: uuid.UUID
    ) -> dict[str, object] | None:
        try:
            draft_result = (
                self.client.from_("mpesa_drafts")
                .select("*")
                .eq("user_id", user_id)
                .eq("id", d_id)
                .limit(1)
                .execute()
            )
            if not draft_result.data:
                return None
            draft = draft_result.data[0]

            if draft.get("status") not in {"pending", "confirmed"}:
                raise ValueError("Only pending M-Pesa drafts can be confirmed.")

            mpesa_code = draft.get("mpesa_code")
            direction = draft.get("direction")
            occurred_at = draft.get("occurred_at")
            if (
                not isinstance(mpesa_code, str)
                or not mpesa_code.strip()
                or direction not in {"sent", "received"}
                or not isinstance(occurred_at, str)
            ):
                raise ValueError("The M-Pesa draft is missing transaction details.")

            existing_transaction = (
                self.client.from_("transactions")
                .select("*")
                .eq("user_id", user_id)
                .eq("transaction_source", "mpesa")
                .eq("transaction_mpesa_code", mpesa_code)
                .limit(1)
                .execute()
            )
            transaction_data = (
                existing_transaction.data[0] if existing_transaction.data else None
            )
            if transaction_data is None:
                transaction = TransactionModel(
                    id=None,
                    user_id=user_id,
                    transaction_date=date.fromisoformat(occurred_at[:10]),
                    transaction_amount=int(draft["amount"]),
                    category_id=int(draft["suggested_category_id"]),
                    transaction_type="expense" if direction == "sent" else "income",
                    transaction_note=str(draft.get("counterparty") or ""),
                    transaction_receipt_url="",
                    transaction_source="mpesa",
                    transaction_mpesa_code=mpesa_code,
                )
                created_transaction = (
                    self.client.from_("transactions")
                    .insert(
                        TransactionModel.model_dump(
                            transaction,
                            exclude_none=True,
                            exclude={"id", "deleted_at"},
                        )
                    )
                    .select("*")
                    .single()
                    .execute()
                )
                if not created_transaction.data:
                    raise ValueError("The M-Pesa transaction could not be created.")
                transaction_data = created_transaction.data

            if transaction_data.get("id") is None:
                raise ValueError("The M-Pesa transaction ID was not returned.")
            transaction_id = int(transaction_data["id"])

            updated_draft = (
                self.client.from_("mpesa_drafts")
                .update({"status": "confirmed", "transaction_id": transaction_id})
                .eq("id", d_id)
                .eq("user_id", user_id)
                .select("*")
                .single()
                .execute()
            )

            if not updated_draft.data:
                raise ValueError(
                    "The transaction was created but the draft could not be confirmed."
                )

            return updated_draft.data
        except Exception:
            raise

    # delete draft
    def deleteDraft(self, d_id: int, user_id: uuid.UUID) -> str:
        try:
            res = (
                self.client.from_("mpesa_drafts")
                .delete()
                .eq("user_id", user_id)
                .eq("id", d_id)
                .execute()
            )

            return "Draft deleted"
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # _______________________________________RECURRING RULES________________________________________________

    # create a recurring rule
    def createRecurringRule(self, r: RecurringRulesModel) -> RecurringRulesModel | None:
        try:
            res = (
                self.client.from_("recurring_rules")
                .insert(
                    r.model_dump(exclude={"id", "created_at", "updated_at"})
                )
                .select("*")
                .single()
                .execute()
            )
            if not res.data:
                return None
            return RecurringRulesModel.model_validate(res.data)
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # get all recurring rules
    def getAllRecurringRules(self, user_id: uuid.UUID) -> list[RecurringRulesModel]:
        try:
            res = (
                self.client.from_("recurring_rules")
                .select("*")
                .eq("user_id", user_id)
                .execute()
                .data
            )

            if not res:
                return []
            return [RecurringRulesModel.model_validate(r) for r in res]
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # delete a rule
    def deleteRecurringRule(self, user_id: uuid.UUID, r_id: int) -> str:
        try:
            res = (
                self.client.from_("recurring_rule")
                .delete()
                .eq("user_id", user_id)
                .eq("id", r_id)
                .execute()
            )

            return "Rule deleted"
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # ___________________________________RECEIPTS________________________________________

    # upload receipt image to storage
    def uploadReceipt(self, img: UploadFile, t_id: int, user_id: uuid.UUID) -> str:
        try:
            file_bytes = img.read()
            path = (
                self.client.storage.from_("transaction_receipts")
                .upload(
                    path=f"transaction_receipts/{user_id}/{img.filename}",
                    file=file_bytes,
                )
                .fullPath
            )
            if not path:
                return "Could not upload receipt"
            response = (
                self.client.from_("transactions")
                .update(
                    {
                        "transaction_receipt_url": path,
                    }
                )
                .eq("id", t_id)
                .eq("user_id", user_id)
                .execute()
            )
            if not response.count:
                return "Receipt url NOT updated "
            return "Receipt url updated"
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # view receipt image
    def getReceiptUrl(self, t_id: int, user_id: uuid.UUID):
        try:
            res = (
                self.client.from_("transactions")
                .select("transaction_receipt_url")
                .eq("id", t_id)
                .eq("user_id", user_id)
                .single()
                .execute()
                .data
            )
            if not res:
                return "Could not find the receipt of that transaction"

            path_to_receipt: str = res["transaction_receipt_url"]  # type: ignore

            response = self.client.storage.from_(
                "transaction_receipts"
            ).create_signed_url(path=path_to_receipt, expires_in=300)
            return response
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise


def get_db():
    try:
        sup = SupabaseDatabase()
        yield sup
    except Exception:
        raise
