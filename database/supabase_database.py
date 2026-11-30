from datetime import date
import uuid

from pydantic import ValidationError

from config.supabase_config import createDatabaseClient
from supabase import SupabaseException
from supabase_auth import AuthResponse, Session, UserResponse
from fastapi import UploadFile


from models.budgets import BudgetsModel
from models.categories import CategoriesModel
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

            return "Transaction deleted"
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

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
    def getAllGoals(self, user_id: uuid.UUID) -> list[GoalsModel] | None:
        try:
            res = (
                self.client.from_("goals").select("*").eq("user_id", user_id).execute()
            )
            if not res.data:
                return None
            return [GoalsModel.model_validate(g) for g in res.data]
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
    ) -> GoalsModel | None:
        try:
            res = (
                self.client.from_("goal_contributions")
                .insert(
                    {
                        "goal_id": g_id,
                        "amount": amount,
                        "user_id": user_id,
                        "updated_at": update_date,
                    }
                )
                .select("")
                .single()
                .execute()
            )
            if not res.data:
                return None

            return GoalsModel.model_validate(res.data)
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
    def createDraft(self, d: MpesaDraftModel) -> MpesaDraftModel | None:
        try:
            res = (
                self.client.from_("mpesa_drafts")
                .insert(MpesaDraftModel.model_dump(d, exclude={"id"}))
                .select("*")
                .single()
                .execute()
            )
            if not res.data:
                return None

            return MpesaDraftModel.model_validate(res.data)
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
        except Exception:
            raise

    # retrieve drafts not confirmed
    def getAllDrafts(self, user_id: uuid.UUID) -> list[MpesaDraftModel] | None:
        try:
            res = (
                self.client.from_("mpesa_drafts")
                .select("*")
                .eq("user_id", user_id)
                .execute()
            )
            if not res.data:
                return None

            return [MpesaDraftModel.model_validate(m) for m in res.data]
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
    ) -> MpesaDraftModel | None:
        try:
            res = (
                self.client.from_("mpesa_drafts")
                .update({"status": "confirmed"})
                .eq("id", d_id)
                .eq("user_id", user_id)
                .select("*")
                .single()
                .execute()
            )

            if not res.data:
                return None
            return MpesaDraftModel.model_validate(res.data)
        except SupabaseException:
            raise
        except ValidationError:
            raise
        except ValueError:
            raise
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
                .insert(r.model_dump())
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
