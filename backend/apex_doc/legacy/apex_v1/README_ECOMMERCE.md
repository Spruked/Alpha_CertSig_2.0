# APEX Protocol Elite X - Complete E-Commerce Platform

*"Minting Verified Reality in the Age of AI Deception"*

## Overview

This is a complete e-commerce platform that combines:
- **APEX Protocol Elite X**: 13-layer forensic document generation
- **TrueMark Mint**: NFT creation and blockchain integration
- **Full E-Commerce**: User authentication, shopping cart, payment processing

## Features

### 🔐 User Authentication
- JWT-based registration and login
- Secure password hashing with bcrypt
- Protected API endpoints

### 🛒 Shopping Cart System
- Add/remove products
- Quantity management
- Persistent cart storage

### 💳 Payment Processing
- Stripe integration
- Secure payment intents
- Webhook handling

### 📄 APEX Document Generation
- 13-layer forensic rendering
- Batch processing
- Cryptographic verification

### 🎨 TrueMark NFT Minting
- Metadata generation
- Blockchain integration
- Mint callback processing

## Quick Start

### 1. Setup Environment

```bash
# Clone or navigate to the project directory
cd /path/to/APEX_DOCS

# Install dependencies
pip install -r requirements.txt

# Or use the setup script
python setup_apex.py
```

### 2. Configure Environment

Edit `.env` file with your settings:

```env
# Database
DATABASE_URL=sqlite:///./apex_ecommerce.db

# JWT
JWT_SECRET_KEY=your-super-secret-key-here

# Stripe (get from https://stripe.com)
STRIPE_SECRET_KEY=sk_test_...
STRIPE_PUBLISHABLE_KEY=pk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...

# Email (optional)
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
```

### 3. Initialize Database

```bash
# Start the API server (this will create the database and tables)
uvicorn api.main:app --reload
```

### 4. Access the Platform

- **Web Interface**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login and get JWT token
- `POST /api/auth/logout` - Logout
- `GET /api/auth/verify` - Verify token validity

### Products
- `GET /api/products/` - List all products
- `GET /api/products/{id}` - Get product details
- `GET /api/products/categories` - Get product categories

### Shopping Cart
- `GET /api/cart/` - Get user's cart
- `POST /api/cart/add` - Add item to cart
- `PUT /api/cart/{item_id}` - Update cart item quantity
- `DELETE /api/cart/{item_id}` - Remove item from cart
- `DELETE /api/cart/` - Clear entire cart

### Checkout & Payments
- `POST /api/checkout/create-payment-intent` - Create Stripe payment intent
- `POST /api/checkout/create-order` - Create order after payment
- `GET /api/checkout/orders` - Get user's order history
- `POST /api/checkout/webhook` - Stripe webhook handler

### APEX Documents
- `POST /api/batch/create` - Generate APEX document batch
- `GET /api/batch/verify/{batch_id}` - Verify batch integrity
- `GET /api/batch/{batch_id}/documents` - Get batch documents
- `GET /api/batch/user/batches` - Get user's batch history

### TrueMark NFTs
- `POST /api/truemark/generate-metadata` - Generate NFT metadata
- `POST /api/truemark/mint-callback` - Process mint completion
- `GET /api/truemark/mint-status/{serial}` - Check minting status

## Product Catalog

The platform comes pre-loaded with these products:

### APEX Document Services
- **Basic**: $25 - Single forensic document
- **Professional**: $200 - Up to 10 documents
- **Enterprise**: $1000 - Unlimited documents

### TrueMark NFT Services
- **Single Mint**: $15 - Mint one APEX document as NFT
- **Collection Mint**: $100 - Mint document collection as NFTs

### Bundles
- **Complete Bundle**: $32 - Document generation + NFT minting

## Demo Script

Run the complete e-commerce demo:

```bash
python demo_ecommerce.py
```

This will demonstrate:
1. User registration and login
2. Product browsing and cart management
3. Checkout and payment processing
4. APEX document generation
5. TrueMark NFT minting

## Architecture

```
APEX E-Commerce Platform
├── Frontend (HTML/JS)
│   ├── Marketplace interface
│   ├── Authentication modals
│   ├── Shopping cart
│   └── Stripe payment forms
├── Backend (FastAPI)
│   ├── Authentication (JWT)
│   ├── Products API
│   ├── Cart management
│   ├── Payment processing
│   ├── APEX document generation
│   └── TrueMark NFT integration
├── Database (SQLAlchemy)
│   ├── Users
│   ├── Products
│   ├── Cart items
│   ├── Orders
│   └── Order items
└── External Services
    ├── Stripe (payments)
    ├── Polygon (blockchain)
    └── Email (notifications)
```

## Security Features

- **JWT Authentication**: Secure token-based auth
- **Password Hashing**: bcrypt with salt
- **API Protection**: Bearer token validation
- **Payment Security**: Stripe PCI compliance
- **Data Encryption**: AES-256 for sensitive data

## Business Model

### Revenue Streams
1. **APEX Generation**: $25-1000 per document batch
2. **TrueMark Minting**: $15-100 per NFT
3. **Royalty Sharing**: 5% on secondary NFT sales

### Target Markets
- **Legal Firms**: Court-admissible digital documents
- **Financial Services**: Fraud-proof documentation
- **NFT Collectors**: Utility NFTs with real backing
- **Government**: National digital infrastructure

## Deployment

### Development
```bash
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

### Production
```bash
# Use a production ASGI server
uvicorn api.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Docker (optional)
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | Database connection string | `sqlite:///./apex_ecommerce.db` |
| `JWT_SECRET_KEY` | JWT signing key | Required |
| `STRIPE_SECRET_KEY` | Stripe secret key | Required for payments |
| `STRIPE_WEBHOOK_SECRET` | Stripe webhook secret | Required for webhooks |
| `SMTP_USERNAME` | Email server username | Optional |

### Database Models

- **Users**: Authentication and profile data
- **Products**: Catalog items with pricing
- **Cart Items**: Shopping cart contents
- **Orders**: Purchase history and status
- **Order Items**: Detailed order contents

## Troubleshooting

### Common Issues

1. **Database Connection Failed**
   - Check `DATABASE_URL` in `.env`
   - Ensure database server is running

2. **Stripe Payments Not Working**
   - Verify Stripe keys in `.env`
   - Check webhook endpoint configuration

3. **JWT Authentication Issues**
   - Ensure `JWT_SECRET_KEY` is set
   - Check token expiration settings

4. **APEX/TrueMark Integration**
   - Verify blockchain RPC endpoints
   - Check contract addresses

### Logs

Check server logs for detailed error information:
```bash
uvicorn api.main:app --reload --log-level info
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is proprietary software. See LICENSE file for details.

## Support

For support and questions:
- Email: support@apexprotocol.com
- Documentation: https://docs.apexprotocol.com
- API Docs: http://localhost:8000/docs (when running)

---

**APEX Protocol Elite X + TrueMark Mint**  
*Where Provenance Meets Commerce*  
*Verified Reality Marketplace*