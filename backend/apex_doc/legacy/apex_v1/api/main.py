# api/main.py
"""
APEX Protocol Elite X - Full E-Commerce API
Complete platform with user authentication, shopping cart, and payment processing
"""

from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
import uvicorn
from contextlib import asynccontextmanager
import os
from pathlib import Path

# Import our modules
from .auth import router as auth_router, get_current_user, User
from .cart import router as cart_router
from .checkout import router as checkout_router
from .products import router as products_router
from .truemark import router as truemark_router
from .batch import router as batch_router

# Database and config
from .database import init_db, get_db
from .config import settings

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    await init_db()
    print("🚀 APEX E-Commerce API Started")
    yield
    # Shutdown
    print("🛑 APEX E-Commerce API Stopped")

# Create FastAPI app
app = FastAPI(
    title="APEX Protocol Elite X - E-Commerce Platform",
    description="Complete verified reality marketplace with APEX documents and TrueMark NFTs",
    version="2.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Include routers
app.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])
app.include_router(products_router, prefix="/api/products", tags=["Products"])
app.include_router(cart_router, prefix="/api/cart", tags=["Shopping Cart"])
app.include_router(checkout_router, prefix="/api/checkout", tags=["Checkout & Payment"])
app.include_router(truemark_router, prefix="/api/truemark", tags=["TrueMark Integration"])
app.include_router(batch_router, prefix="/api/batch", tags=["APEX Batch"])

@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main marketplace page"""
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>APEX Protocol Elite X - Verified Reality Marketplace</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <script src="https://js.stripe.com/v3/"></script>
    </head>
    <body class="bg-gray-50">
        <div id="app" class="min-h-screen">
            <!-- Header -->
            <header class="bg-white shadow-sm border-b">
                <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                    <div class="flex justify-between items-center py-4">
                        <div class="flex items-center">
                            <h1 class="text-2xl font-bold text-gray-900">APEX Protocol</h1>
                            <span class="ml-2 text-sm text-gray-500">Verified Reality Marketplace</span>
                        </div>
                        <div id="auth-buttons" class="flex items-center space-x-4">
                            <button id="login-btn" class="text-blue-600 hover:text-blue-800">Login</button>
                            <button id="register-btn" class="bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700">Register</button>
                        </div>
                        <div id="user-menu" class="hidden flex items-center space-x-4">
                            <span id="user-email" class="text-gray-700"></span>
                            <button id="cart-btn" class="relative">
                                <svg class="w-6 h-6 text-gray-700" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 3h2l.4 2M7 13h10l4-8H5.4m0 0L7 13m0 0l-1.1 5H19M7 13l-1.1 5M7 13h10m0 0v8a2 2 0 01-2 2H9a2 2 0 01-2-2v-8z"/>
                                </svg>
                                <span id="cart-count" class="absolute -top-2 -right-2 bg-red-500 text-white text-xs rounded-full h-5 w-5 flex items-center justify-center hidden">0</span>
                            </button>
                            <button id="logout-btn" class="text-red-600 hover:text-red-800">Logout</button>
                        </div>
                    </div>
                </div>
            </header>

            <!-- Main Content -->
            <main class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
                <!-- Hero Section -->
                <div class="text-center mb-12">
                    <h2 class="text-4xl font-bold text-gray-900 mb-4">Mint Verified Reality</h2>
                    <p class="text-xl text-gray-600 max-w-3xl mx-auto">
                        Transform forensic documents into immutable blockchain assets.
                        APEX creates mathematically provable documents, TrueMark mints them as NFTs.
                    </p>
                </div>

                <!-- Products Grid -->
                <div id="products-grid" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
                    <!-- Products will be loaded here -->
                </div>

                <!-- Cart Sidebar -->
                <div id="cart-sidebar" class="fixed right-0 top-0 h-full w-96 bg-white shadow-lg transform translate-x-full transition-transform duration-300 z-50">
                    <div class="p-6">
                        <div class="flex justify-between items-center mb-6">
                            <h3 class="text-lg font-semibold">Shopping Cart</h3>
                            <button id="close-cart" class="text-gray-400 hover:text-gray-600">
                                <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
                                </svg>
                            </button>
                        </div>
                        <div id="cart-items" class="space-y-4">
                            <!-- Cart items will be loaded here -->
                        </div>
                        <div id="cart-total" class="border-t pt-4 mt-6">
                            <div class="flex justify-between text-lg font-semibold">
                                <span>Total:</span>
                                <span id="total-amount">$0.00</span>
                            </div>
                            <button id="checkout-btn" class="w-full bg-blue-600 text-white py-3 rounded-md hover:bg-blue-700 mt-4 disabled:opacity-50" disabled>
                                Proceed to Checkout
                            </button>
                        </div>
                    </div>
                </div>

                <!-- Auth Modal -->
                <div id="auth-modal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center hidden z-50">
                    <div class="bg-white p-8 rounded-lg w-full max-w-md">
                        <div id="login-form">
                            <h3 class="text-xl font-semibold mb-4">Login</h3>
                            <form id="login-form-element" class="space-y-4">
                                <div>
                                    <label class="block text-sm font-medium text-gray-700">Email</label>
                                    <input type="email" id="login-email" class="mt-1 block w-full border-gray-300 rounded-md shadow-sm" required>
                                </div>
                                <div>
                                    <label class="block text-sm font-medium text-gray-700">Password</label>
                                    <input type="password" id="login-password" class="mt-1 block w-full border-gray-300 rounded-md shadow-sm" required>
                                </div>
                                <button type="submit" class="w-full bg-blue-600 text-white py-2 rounded-md hover:bg-blue-700">Login</button>
                            </form>
                            <p class="mt-4 text-center">
                                Don't have an account?
                                <button id="switch-to-register" class="text-blue-600 hover:text-blue-800">Register</button>
                            </p>
                        </div>
                        <div id="register-form" class="hidden">
                            <h3 class="text-xl font-semibold mb-4">Register</h3>
                            <form id="register-form-element" class="space-y-4">
                                <div>
                                    <label class="block text-sm font-medium text-gray-700">Email</label>
                                    <input type="email" id="register-email" class="mt-1 block w-full border-gray-300 rounded-md shadow-sm" required>
                                </div>
                                <div>
                                    <label class="block text-sm font-medium text-gray-700">Password</label>
                                    <input type="password" id="register-password" class="mt-1 block w-full border-gray-300 rounded-md shadow-sm" required>
                                </div>
                                <div>
                                    <label class="block text-sm font-medium text-gray-700">Confirm Password</label>
                                    <input type="password" id="register-confirm-password" class="mt-1 block w-full border-gray-300 rounded-md shadow-sm" required>
                                </div>
                                <button type="submit" class="w-full bg-blue-600 text-white py-2 rounded-md hover:bg-blue-700">Register</button>
                            </form>
                            <p class="mt-4 text-center">
                                Already have an account?
                                <button id="switch-to-login" class="text-blue-600 hover:text-blue-800">Login</button>
                            </p>
                        </div>
                        <button id="close-auth-modal" class="absolute top-4 right-4 text-gray-400 hover:text-gray-600">×</button>
                    </div>
                </div>

                <!-- Checkout Modal -->
                <div id="checkout-modal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center hidden z-50">
                    <div class="bg-white p-8 rounded-lg w-full max-w-2xl max-h-screen overflow-y-auto">
                        <h3 class="text-2xl font-semibold mb-6">Checkout</h3>
                        <div id="checkout-content">
                            <!-- Checkout form will be loaded here -->
                        </div>
                    </div>
                </div>
            </main>
        </div>

        <script src="/static/js/marketplace.js"></script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "APEX E-Commerce API"}

@app.get("/api/me")
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user information"""
    return {
        "id": current_user.id,
        "email": current_user.email,
        "created_at": current_user.created_at
    }

if __name__ == "__main__":
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )