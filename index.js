import { logs } from 'https://cdn.jsdelivr.net/npm/@opentelemetry/api-logs@0.203.0/+esm';
import { OTLPLogExporter } from 'https://cdn.jsdelivr.net/npm/@opentelemetry/exporter-logs-otlp-http@0.203.0/+esm';
import {
  BatchLogRecordProcessor,
  LoggerProvider,
} from 'https://cdn.jsdelivr.net/npm/@opentelemetry/sdk-logs@0.203.0/+esm';
import { loadScript } from 'https://cdn.jsdelivr.net/npm/@paypal/paypal-js@8.1.2/+esm';

// OpenTelemetry Configuration
const OTEL_CONFIG = {
  endpoint: 'https://otel.xiaopotato.top',
  serviceName: 'paypal-microfrontend-frontend',
  serviceVersion: '1.0.0',
  environment: 'development',
};

// Initialize OpenTelemetry logging
let logger;
try {
  const logExporter = new OTLPLogExporter({
    url: `${OTEL_CONFIG.endpoint}/v1/logs`,
    headers: {
      'Content-Type': 'application/json',
    },
  });

  const logProcessor = new BatchLogRecordProcessor(logExporter);
  const loggerProvider = new LoggerProvider({
    resource: {
      attributes: {
        'service.name': OTEL_CONFIG.serviceName,
        'service.version': OTEL_CONFIG.serviceVersion,
        'deployment.environment': OTEL_CONFIG.environment,
      },
    },
  });

  loggerProvider.addLogRecordProcessor(logProcessor);
  logs.setGlobalLoggerProvider(loggerProvider);
  logger = loggerProvider.getLogger('paypal-frontend');

  // Log successful initialization
  logger.emit({
    severityText: 'INFO',
    body: 'OpenTelemetry logging initialized successfully',
    attributes: {
      component: 'opentelemetry-init',
      status: 'success',
    },
  });
} catch (error) {
  console.warn('Failed to initialize OpenTelemetry logging:', error);
  // Fallback to console logging
  logger = {
    emit: (logRecord) => {
      console.log(
        `[${logRecord.severityText}] ${logRecord.body}`,
        logRecord.attributes
      );
    },
  };
}

// Utility function for structured logging
function logEvent(severity, message, attributes = {}) {
  logger.emit({
    severityText: severity,
    body: message,
    attributes: {
      component: 'paypal-frontend',
      timestamp: new Date().toISOString(),
      user_agent: navigator.userAgent,
      url: window.location.href,
      ...attributes,
    },
  });
}

// Log page load
logEvent('INFO', 'Page loaded', {
  event: 'page_load',
  referrer: document.referrer,
});

class Year extends HTMLElement {
  connectedCallback() {
    this.innerHTML = new Date().getFullYear();
    logEvent('DEBUG', 'Year component rendered', {
      component: 'x-date',
      year: new Date().getFullYear(),
    });
  }
}

customElements.define('x-date', Year);

class PayPal extends HTMLElement {
  static observedAttributes = ['amount'];

  constructor() {
    super();
    this.orderId = null;
    this.paymentStatus = 'initialized';
  }

  async connectedCallback() {
    const startTime = performance.now();
    const nAmount = this.getAttribute('amount');
    const sCurrency = this.getAttribute('currency');

    logEvent('INFO', 'PayPal component initializing', {
      component: 'x-paypal',
      amount: nAmount,
      currency: sCurrency,
    });

    try {
      // Fetch client ID
      const res = await fetch(import.meta.url.replace('index.js', 'clientid'));
      const oClient = await res.json();

      if (!oClient.clientid) {
        throw new Error('PayPal client ID not configured');
      }

      this.innerHTML = `
                <div id="paypal-button-container"></div>
                <p id="result-message"></p>
            `;

      // Load PayPal SDK
      let paypal;
      try {
        paypal = await loadScript({
          clientId: oClient.clientid,
          currency: sCurrency,
        });

        paypal.resultMessage = (sMessage) => {
          document.querySelector('#result-message').innerHTML = sMessage;
          logEvent('INFO', 'PayPal result message updated', {
            component: 'x-paypal',
            message: sMessage,
          });
        };
      } catch (error) {
        logEvent('ERROR', 'Failed to load PayPal SDK', {
          component: 'x-paypal',
          error: error.message,
        });
        throw error;
      }

      if (paypal) {
        await this.setupPayPalButtons(paypal, nAmount, sCurrency);
      }

      const loadTime = performance.now() - startTime;
      logEvent('INFO', 'PayPal component initialized successfully', {
        component: 'x-paypal',
        load_time_ms: loadTime,
        status: 'success',
      });
    } catch (error) {
      logEvent('ERROR', 'PayPal component initialization failed', {
        component: 'x-paypal',
        error: error.message,
        stack: error.stack,
      });

      this.innerHTML = `
                <div style="color: red; padding: 20px; border: 1px solid red;">
                    <h3>PayPal Initialization Error</h3>
                    <p>${error.message}</p>
                    <p>Please check the console for more details.</p>
                </div>
            `;
    }
  }

  async setupPayPalButtons(paypal, amount, currency) {
    try {
      await paypal
        .Buttons({
          style: {
            shape: 'rect',
            layout: 'vertical',
            color: 'gold',
            label: 'paypal',
          },
          message: {
            amount: amount,
          },
          async createOrder() {
            const startTime = performance.now();
            logEvent('INFO', 'Creating PayPal order', {
              component: 'x-paypal',
              event: 'create_order_start',
              amount: amount,
              currency: currency,
            });

            try {
              const response = await fetch(
                import.meta.url.replace('index.js', 'orders'),
                {
                  method: 'POST',
                  headers: {
                    'Content-Type': 'application/json',
                  },
                  body: JSON.stringify({
                    cart: [
                      {
                        id: 'YOUR_PRODUCT_ID',
                        quantity: 'YOUR_PRODUCT_QUANTITY',
                        amount: amount,
                        currency: currency,
                      },
                    ],
                  }),
                }
              );

              const orderData = await response.json();

              if (orderData.id) {
                logEvent('INFO', 'PayPal order created successfully', {
                  component: 'x-paypal',
                  event: 'create_order_success',
                  order_id: orderData.id,
                  response_time_ms: performance.now() - startTime,
                });
                return orderData.id;
              }

              const errorDetail = orderData?.details?.[0];
              const errorMessage = errorDetail
                ? `${errorDetail.issue} ${errorDetail.description} (${orderData.debug_id})`
                : JSON.stringify(orderData);

              logEvent('ERROR', 'Failed to create PayPal order', {
                component: 'x-paypal',
                event: 'create_order_failed',
                error: errorMessage,
                response_time_ms: performance.now() - startTime,
              });

              throw new Error(errorMessage);
            } catch (error) {
              logEvent('ERROR', 'PayPal order creation error', {
                component: 'x-paypal',
                event: 'create_order_error',
                error: error.message,
                response_time_ms: performance.now() - startTime,
              });

              paypal.resultMessage(
                `Could not initiate PayPal Checkout...<br><br>${error}`
              );
            }
          },

          async onApprove(data, actions) {
            const startTime = performance.now();
            logEvent('INFO', 'PayPal payment approved', {
              component: 'x-paypal',
              event: 'payment_approved',
              order_id: data.orderID,
            });

            try {
              const response = await fetch(
                import.meta.url.replace('index.js', `capture/${data.orderID}`),
                {
                  method: 'POST',
                  headers: {
                    'Content-Type': 'application/json',
                  },
                }
              );

              const orderData = await response.json();
              const errorDetail = orderData?.details?.[0];

              if (errorDetail?.issue === 'INSTRUMENT_DECLINED') {
                logEvent('WARN', 'PayPal instrument declined, restarting', {
                  component: 'x-paypal',
                  event: 'instrument_declined',
                  order_id: data.orderID,
                });
                return actions.restart();
              } else if (errorDetail) {
                logEvent('ERROR', 'PayPal capture failed', {
                  component: 'x-paypal',
                  event: 'capture_failed',
                  order_id: data.orderID,
                  error: errorDetail.description,
                });
                throw new Error(
                  `${errorDetail.description} (${orderData.debug_id})`
                );
              } else if (!orderData.purchase_units) {
                logEvent('ERROR', 'PayPal capture response invalid', {
                  component: 'x-paypal',
                  event: 'capture_invalid_response',
                  order_id: data.orderID,
                  response: JSON.stringify(orderData),
                });
                throw new Error(JSON.stringify(orderData));
              } else {
                const transaction =
                  orderData?.purchase_units?.[0]?.payments?.captures?.[0] ||
                  orderData?.purchase_units?.[0]?.payments?.authorizations?.[0];

                logEvent('INFO', 'PayPal transaction completed successfully', {
                  component: 'x-paypal',
                  event: 'transaction_success',
                  order_id: data.orderID,
                  transaction_id: transaction.id,
                  status: transaction.status,
                  response_time_ms: performance.now() - startTime,
                });

                paypal.resultMessage(
                  `Transaction ${transaction.status}: ${transaction.id}<br>
                                <br>See console for all available details`
                );
              }
            } catch (error) {
              logEvent('ERROR', 'PayPal capture error', {
                component: 'x-paypal',
                event: 'capture_error',
                order_id: data.orderID,
                error: error.message,
                response_time_ms: performance.now() - startTime,
              });

              paypal.resultMessage(
                `Sorry, your transaction could not be processed...<br><br>${error}`
              );
            }
          },
        })
        .render('#paypal-button-container');
    } catch (error) {
      logEvent('ERROR', 'Failed to render PayPal buttons', {
        component: 'x-paypal',
        error: error.message,
      });
      throw error;
    }
  }
}

customElements.define('x-paypal', PayPal);

// Log successful component registration
logEvent('INFO', 'All custom elements registered successfully', {
  component: 'component-registration',
  elements: ['x-date', 'x-paypal'],
});
