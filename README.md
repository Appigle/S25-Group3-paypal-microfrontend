## FastAPI for Microfrontends with OpenTelemetry

A comprehensive microfrontend architecture project demonstrating PayPal payment integration with full observability using OpenTelemetry.

url: p4l.xiaopotato.top
![paypal-mircrofrontend](./screenshots/paypal-mircrofrontend.png)

### 🚀 Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp env.example .env
# Edit .env with your PayPal credentials and OpenTelemetry endpoint

# Run the application
python app.py
```

### 🌐 Access Points

- **Frontend**: `http://localhost:8080`
- **API Documentation**: `http://localhost:8080/docs`
- **Health Check**: `http://localhost:8080/health`
- **Metrics**: `http://localhost:8080/metrics`

### 🔍 Features

- **Microfrontend Architecture**: Web components for modular development
- **PayPal Integration**: Complete payment processing workflow
- **OpenTelemetry Observability**: Comprehensive tracing, metrics, and logging
- **FastAPI Backend**: Modern Python web framework with auto-documentation
- **Docker Support**: Containerized deployment with health checks

### 📊 Observability

This project includes comprehensive OpenTelemetry integration for:

- **Distributed Tracing**: Track requests across frontend and backend
- **Metrics Collection**: Monitor performance and business metrics
- **Structured Logging**: Consistent logging with correlation IDs
- **Performance Monitoring**: Response time tracking and analysis

**Telemetry Endpoint**: `https://otel.xiaopotato.top`

### 🐳 Docker Deployment

```bash
# Using Docker Compose
docker-compose up -d

# Or build and run manually
docker build -t paypal-microfrontend .
docker run -p 8084:8080 --env-file .env paypal-microfrontend
```

### 📚 Documentation

- **OpenTelemetry Setup**: See [OPENTELEMETRY_SETUP.md](OPENTELEMETRY_SETUP.md) for detailed observability configuration
- **API Reference**: Visit `/docs` endpoint for interactive API documentation
- **Component Usage**: Check individual markdown files for component documentation

### 🔧 Configuration

Key environment variables:

- `PAYPAL_CLIENT_ID`: Your PayPal application client ID
- `PAYPAL_CLIENT_SECRET`: Your PayPal application secret
- `OTLP_ENDPOINT`: OpenTelemetry collector endpoint (`https://otel.xiaopotato.top`)
- `ENVIRONMENT`: Deployment environment (development/production)

### 🧪 Testing

```bash
# Health check
curl http://localhost:8080/health

# Test PayPal integration
curl -X POST http://localhost:8080/orders \
  -H "Content-Type: application/json" \
  -d '{"cart":[{"amount":"10.00","currency":"USD"}]}'
```

### 📈 Monitoring

The application automatically generates:

- Request/response traces
- Performance metrics
- Error tracking
- Business operation logs

All telemetry data is sent to your configured OpenTelemetry collector at `https://otel.xiaopotato.top` for analysis and visualization.
