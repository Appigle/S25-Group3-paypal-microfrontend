import uvicorn
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os
import logging
import time

from paypalserversdk.http.auth.o_auth_2 import ClientCredentialsAuthCredentials

from paypalserversdk.logging.configuration.api_logging_configuration import (

    LoggingConfiguration,

    RequestLoggingConfiguration,

    ResponseLoggingConfiguration,

)

from paypalserversdk.paypal_serversdk_client import PaypalServersdkClient

from paypalserversdk.controllers.orders_controller import OrdersController

from paypalserversdk.controllers.payments_controller import PaymentsController

from paypalserversdk.models.amount_with_breakdown import AmountWithBreakdown

from paypalserversdk.models.checkout_payment_intent import CheckoutPaymentIntent

from paypalserversdk.models.order_request import OrderRequest

from paypalserversdk.models.capture_request import CaptureRequest

from paypalserversdk.models.money import Money

from paypalserversdk.models.shipping_details import ShippingDetails

from paypalserversdk.models.shipping_option import ShippingOption

from paypalserversdk.models.shipping_type import ShippingType

from paypalserversdk.models.purchase_unit_request import PurchaseUnitRequest

from paypalserversdk.models.payment_source import PaymentSource

from paypalserversdk.models.card_request import CardRequest

from paypalserversdk.models.card_attributes import CardAttributes

from paypalserversdk.models.card_verification import CardVerification

from paypalserversdk.api_helper import ApiHelper

# Import OpenTelemetry configuration
from otel_config import setup_opentelemetry, create_custom_span, log_paypal_operation

load_dotenv()
app = FastAPI()

# Setup OpenTelemetry
tracer, meter, request_counter, request_duration = setup_opentelemetry(app)

origins = [
    "*"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Middleware for request timing and metrics


@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()

    # Add request ID if not present
    if "X-Request-ID" not in request.headers:
        request.headers.__dict__["_list"].append(
            (b"x-request-id", str(hash(request.url)).encode())
        )

    response = await call_next(request)

    # Record metrics
    process_time = time.time() - start_time
    request_counter.add(1, {"method": request.method,
                        "path": request.url.path, "status_code": response.status_code})
    request_duration.record(
        process_time, {"method": request.method, "path": request.url.path})

    response.headers["X-Process-Time"] = str(process_time)
    return response


@app.get("/clientid")
async def clientid():
    with create_custom_span(tracer, "get_client_id") as span:
        span.set_attribute("endpoint", "/clientid")
        span.set_attribute("method", "GET")

        client_id = os.environ.get('PAYPAL_CLIENT_ID')
        span.set_attribute("paypal.client_id_present", bool(client_id))

        return {
            "clientid": client_id
        }

paypal_client: PaypalServersdkClient = PaypalServersdkClient(

    client_credentials_auth_credentials=ClientCredentialsAuthCredentials(

        o_auth_client_id=os.getenv("PAYPAL_CLIENT_ID"),

        o_auth_client_secret=os.getenv("PAYPAL_CLIENT_SECRET"),

    ),

    logging_configuration=LoggingConfiguration(

        log_level=logging.INFO,

        # Disable masking of sensitive headers for Sandbox testing.

        # This should be set to True (the default if unset)in production.

        mask_sensitive_headers=False,

        request_logging_config=RequestLoggingConfiguration(

            log_headers=True, log_body=True

        ),

        response_logging_config=ResponseLoggingConfiguration(

            log_headers=True, log_body=True

        ),

    ),

)


orders_controller: OrdersController = paypal_client.orders
payments_controller: PaymentsController = paypal_client.payments


@app.post("/orders")
async def create_order(request: Request):
    with create_custom_span(tracer, "create_paypal_order") as span:
        span.set_attribute("endpoint", "/orders")
        span.set_attribute("method", "POST")

        try:
            request_body = await request.json()
            cart = request_body["cart"]

            span.set_attribute("paypal.cart_items", len(cart))
            span.set_attribute("paypal.currency", cart[0]['currency'])
            span.set_attribute("paypal.amount", cart[0]['amount'])

            # use the cart information passed from the front-end to calculate the order amount detals

            order = orders_controller.orders_create(

                {

                    "body": OrderRequest(

                        intent=CheckoutPaymentIntent.CAPTURE,

                        purchase_units=[

                            PurchaseUnitRequest(

                                amount=AmountWithBreakdown(

                                    currency_code=cart[0]['currency'],

                                    value=cart[0]['amount'],

                                ),


                            )

                        ],


                    )

                }

            )

            span.set_attribute("paypal.order_id", order.body.id if order.body and hasattr(
                order.body, 'id') else "unknown")
            span.set_attribute("paypal.order_status", "created")

            return order.body

        except Exception as e:
            span.set_attribute("paypal.error", str(e))
            span.set_attribute("paypal.order_status", "failed")
            raise


@app.post("/capture/{order_id}")
def capture_order(order_id: str):
    with create_custom_span(tracer, "capture_paypal_order") as span:
        span.set_attribute("endpoint", f"/capture/{order_id}")
        span.set_attribute("method", "POST")
        span.set_attribute("paypal.order_id", order_id)

        try:
            order = orders_controller.orders_capture(

                {"id": order_id, "prefer": "return=representation"}

            )

            span.set_attribute("paypal.capture_status", "success")
            if order.body and hasattr(order.body, 'status'):
                span.set_attribute("paypal.order_status", order.body.status)

            return order.body

        except Exception as e:
            span.set_attribute("paypal.error", str(e))
            span.set_attribute("paypal.capture_status", "failed")
            raise

# Health check endpoint for monitoring


@app.get("/health")
async def health_check():
    with create_custom_span(tracer, "health_check") as span:
        span.set_attribute("endpoint", "/health")
        span.set_attribute("method", "GET")

        return {
            "status": "healthy",
            "service": "paypal-microfrontend",
            "timestamp": time.time()
        }

# Metrics endpoint for Prometheus scraping


@app.get("/metrics")
async def metrics():
    with create_custom_span(tracer, "get_metrics") as span:
        span.set_attribute("endpoint", "/metrics")
        span.set_attribute("method", "GET")

        # This would typically return Prometheus-formatted metrics
        # For now, return basic service info
        return {
            "service": "paypal-microfrontend",
            "metrics_available": True,
            "tracing_enabled": True
        }

app.mount('/', StaticFiles(directory=".", html=True), name="src")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
