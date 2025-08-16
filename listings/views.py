import uuid, json, decimal, logging, requests
from django.conf import settings
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET
from django.utils import timezone

from .models import Booking, Payment
from .tasks import send_payment_confirmation

logger = logging.getLogger(__name__)

CHAPA_INIT_URL = f"{getattr(settings, 'CHAPA_BASE_URL', 'https://api.chapa.co')}/v1/transaction/initialize"
CHAPA_VERIFY_URL_TMPL = f"{getattr(settings, 'CHAPA_BASE_URL', 'https://api.chapa.co')}/v1/transaction/verify/{{tx_ref}}"

def _auth_headers():
    return {
        "Authorization": f"Bearer {settings.CHAPA_SECRET_KEY}",
        "Content-Type": "application/json",
    }

@csrf_exempt
@require_POST
def initiate_payment(request):
    try:
        data = json.loads(request.body.decode())
        user_email = data["user_email"]
        listing_name = data.get("listing_name", "Booking")
        amount = decimal.Decimal(str(data["amount"]))
        currency = data.get("currency", "ETB")
        first_name = data.get("first_name", "Guest")
        last_name = data.get("last_name", "User")
        callback_url = data.get("callback_url")  # optional
        return_url = data.get("return_url")  # optional
    except Exception as e:
        return HttpResponseBadRequest(json.dumps({"error": "Invalid payload", "detail": str(e)}), content_type="application/json")

    booking = Booking.objects.create(user_email=user_email, listing_name=listing_name, amount=amount, currency=currency)

    tx_ref = f"TRX-{uuid.uuid4().hex[:16]}"
    payment = Payment.objects.create(booking=booking, amount=amount, currency=currency, tx_ref=tx_ref, status="Pending")

    payload = {
        "amount": str(amount),
        "currency": currency,
        "email": user_email,
        "first_name": first_name,
        "last_name": last_name,
        "tx_ref": tx_ref,
    }
    if callback_url:
        payload["callback_url"] = callback_url
    if return_url:
        payload["return_url"] = return_url

    try:
        resp = requests.post(CHAPA_INIT_URL, headers=_auth_headers(), data=json.dumps(payload), timeout=30)
        resp_data = resp.json()
        payment.raw_initialize = resp_data
        if resp.status_code == 200 and resp_data.get("status") == "success":
            data_inner = resp_data.get("data", {}) or {}
            payment.checkout_url = data_inner.get("checkout_url", "")
            payment.chapa_txn_id = data_inner.get("reference", "") or data_inner.get("txn_id", "")
            payment.save(update_fields=["raw_initialize", "checkout_url", "chapa_txn_id"])
            return JsonResponse({"status": "success", "checkout_url": payment.checkout_url, "tx_ref": tx_ref, "booking_id": booking.id})
        else:
            payment.status = "Failed"
            payment.save(update_fields=["status", "raw_initialize"])
            return JsonResponse({"status": "failed", "detail": resp_data}, status=400)
    except Exception as e:
        payment.status = "Failed"
        payment.save(update_fields=["status"])
        logger.exception("Chapa init error")
        return JsonResponse({"status": "error", "detail": str(e)}, status=500)

@csrf_exempt
@require_GET
def verify_payment(request):
    tx_ref = request.GET.get("tx_ref")
    if not tx_ref:
        return HttpResponseBadRequest(json.dumps({"error": "tx_ref is required"}), content_type="application/json")

    try:
        payment = Payment.objects.get(tx_ref=tx_ref)
    except Payment.DoesNotExist:
        return JsonResponse({"status": "error", "detail": "Payment not found"}, status=404)

    url = CHAPA_VERIFY_URL_TMPL.format(tx_ref=tx_ref)
    try:
        resp = requests.get(url, headers=_auth_headers(), timeout=30)
        data = resp.json()
        payment.raw_verify = data

        if resp.status_code == 200 and data.get("status") == "success":
            # Chapa returns data.status == "success" on successful charge
            d = data.get("data", {}) or {}
            if (d.get("status") or "").lower() == "success":
                payment.status = "Completed"
                payment.save(update_fields=["status", "raw_verify"])
                # Send confirmation email in background
                send_payment_confirmation.delay(payment.booking.user_email, payment.booking.id, payment.tx_ref)
                return JsonResponse({"status": "success", "message": "Payment verified", "booking_id": payment.booking.id})
            else:
                payment.status = "Pending"
                payment.save(update_fields=["status", "raw_verify"])
                return JsonResponse({"status": "pending", "message": "Payment not completed yet"})
        else:
            payment.status = "Failed"
            payment.save(update_fields=["status", "raw_verify"])
            return JsonResponse({"status": "failed", "detail": data}, status=400)
    except Exception as e:
        payment.status = "Failed"
        payment.save(update_fields=["status"])
        return JsonResponse({"status": "error", "detail": str(e)}, status=500)
