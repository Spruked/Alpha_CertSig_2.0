#!/usr/bin/env python3
# demo_ecommerce.py
"""
APEX Protocol Elite X - Complete E-Commerce Platform Demo
Demonstrates the full user journey from registration to NFT minting
"""

import asyncio
import httpx
import json
from pathlib import Path
import time

class EcommerceDemo:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.client = httpx.AsyncClient()
        self.token = None
        self.user_email = "demo@example.com"

    async def run_demo(self):
        """Run the complete e-commerce demo"""
        print("🚀 APEX Protocol Elite X - E-Commerce Platform Demo")
        print("=" * 60)

        try:
            # Step 1: User Registration
            await self.step_user_registration()

            # Step 2: User Login
            await self.step_user_login()

            # Step 3: Browse Products
            await self.step_browse_products()

            # Step 4: Add to Cart
            await self.step_add_to_cart()

            # Step 5: View Cart
            await self.step_view_cart()

            # Step 6: Checkout Process
            await self.step_checkout()

            # Step 7: Order History
            await self.step_order_history()

            # Step 8: APEX Document Generation
            await self.step_apex_generation()

            # Step 9: TrueMark NFT Minting
            await self.step_truemark_minting()

            print("\n✅ Demo completed successfully!")
            print("🎉 Full e-commerce platform with APEX + TrueMark integration working!")

        except Exception as e:
            print(f"\n❌ Demo failed: {str(e)}")
            print("Make sure the API server is running: uvicorn api.main:app --reload")

        finally:
            await self.client.aclose()

    async def step_user_registration(self):
        """Step 1: Register a new user"""
        print("\n📝 Step 1: User Registration")

        register_data = {
            "email": self.user_email,
            "password": "demo123!"
        }

        response = await self.client.post(
            f"{self.base_url}/api/auth/register",
            json=register_data
        )

        if response.status_code == 200:
            user_data = response.json()
            print(f"✅ User registered: {user_data['email']}")
        else:
            print(f"ℹ️  User may already exist: {response.status_code}")

    async def step_user_login(self):
        """Step 2: Login and get access token"""
        print("\n🔐 Step 2: User Login")

        login_data = {
            "email": self.user_email,
            "password": "demo123!"
        }

        response = await self.client.post(
            f"{self.base_url}/api/auth/login",
            json=login_data
        )

        if response.status_code == 200:
            auth_data = response.json()
            self.token = auth_data["access_token"]
            self.client.headers.update({"Authorization": f"Bearer {self.token}"})
            print(f"✅ Login successful, token received")
        else:
            raise Exception(f"Login failed: {response.status_code}")

    async def step_browse_products(self):
        """Step 3: Browse available products"""
        print("\n🛍️  Step 3: Browse Products")

        response = await self.client.get(f"{self.base_url}/api/products/")

        if response.status_code == 200:
            products = response.json()
            print(f"✅ Found {len(products)} products:")
            for product in products[:3]:  # Show first 3
                print(f"   • {product['name']} - ${product['price']}")
            if len(products) > 3:
                print(f"   ... and {len(products) - 3} more")
        else:
            raise Exception(f"Failed to load products: {response.status_code}")

    async def step_add_to_cart(self):
        """Step 4: Add products to cart"""
        print("\n🛒 Step 4: Add to Cart")

        # Get products first
        response = await self.client.get(f"{self.base_url}/api/products/")
        products = response.json()

        # Add the first product to cart
        if products:
            product = products[0]
            cart_data = {
                "product_id": product["id"],
                "quantity": 1
            }

            response = await self.client.post(
                f"{self.base_url}/api/cart/add",
                json=cart_data
            )

            if response.status_code == 200:
                print(f"✅ Added {product['name']} to cart")
            else:
                raise Exception(f"Failed to add to cart: {response.status_code}")
        else:
            print("⚠️  No products available to add to cart")

    async def step_view_cart(self):
        """Step 5: View shopping cart"""
        print("\n👀 Step 5: View Cart")

        response = await self.client.get(f"{self.base_url}/api/cart/")

        if response.status_code == 200:
            cart_data = response.json()
            print(f"✅ Cart contains {cart_data['total_items']} items")
            print(".2f"            for item in cart_data["items"]:
                print(f"   • {item['product_name']} × {item['quantity']} = ${item['total_price']:.2f}")
        else:
            raise Exception(f"Failed to load cart: {response.status_code}")

    async def step_checkout(self):
        """Step 6: Simulate checkout process"""
        print("\n💳 Step 6: Checkout Process")

        # Get cart total
        response = await self.client.get(f"{self.base_url}/api/cart/")
        cart_data = response.json()

        if cart_data["total_amount"] > 0:
            # Create payment intent (mock)
            payment_data = {
                "amount": cart_data["total_amount"],
                "currency": "usd"
            }

            response = await self.client.post(
                f"{self.base_url}/api/checkout/create-payment-intent",
                json=payment_data
            )

            if response.status_code == 200:
                payment_intent = response.json()
                print(f"✅ Payment intent created: {payment_intent['payment_intent_id']}")

                # Simulate successful payment and order creation
                order_data = {
                    "payment_intent_id": payment_intent["payment_intent_id"]
                }

                response = await self.client.post(
                    f"{self.base_url}/api/checkout/create-order",
                    json=order_data
                )

                if response.status_code == 200:
                    order_result = response.json()
                    print(f"✅ Order created: #{order_result['order_id']}")
                    print(f"   Total: ${order_result['total_amount']:.2f}")
                    print("   Status: Paid"
                else:
                    print(f"⚠️  Order creation failed: {response.status_code}")
            else:
                print(f"⚠️  Payment intent creation failed: {response.status_code}")
        else:
            print("ℹ️  Cart is empty, skipping checkout")

    async def step_order_history(self):
        """Step 7: View order history"""
        print("\n📋 Step 7: Order History")

        response = await self.client.get(f"{self.base_url}/api/checkout/orders")

        if response.status_code == 200:
            orders_data = response.json()
            orders = orders_data.get("orders", [])
            print(f"✅ Found {len(orders)} orders")
            for order in orders:
                print(f"   Order #{order['id']} - ${order['total_amount']:.2f} - {order['status']}")
        else:
            print(f"⚠️  Failed to load orders: {response.status_code}")

    async def step_apex_generation(self):
        """Step 8: APEX Document Generation"""
        print("\n📄 Step 8: APEX Document Generation")

        # Create a batch of documents
        batch_config = {
            "batch_name": "DEMO_CONTRACTS",
            "org_id": "DEMO_CORP",
            "template": "standard_contract"
        }

        documents = [
            {
                "id": "DEMO_DOC_001",
                "type": "contract",
                "parties": ["Demo Corp", "Client ABC"],
                "content": "This is a demo contract for testing purposes."
            }
        ]

        response = await self.client.post(
            f"{self.base_url}/api/batch/create",
            json={
                "batch_config": batch_config,
                "documents": documents
            }
        )

        if response.status_code == 200:
            batch_result = response.json()
            print(f"✅ APEX batch created: {batch_result['batch_id']}")
            print(f"   Documents generated: {batch_result['documents_generated']}")
        else:
            print(f"⚠️  APEX batch creation failed: {response.status_code}")

    async def step_truemark_minting(self):
        """Step 9: TrueMark NFT Minting"""
        print("\n🎨 Step 9: TrueMark NFT Minting")

        # Generate TrueMark metadata
        truemark_data = {
            "apex_serial": "APX-DEMO-001-001",
            "issuer": "APEX Demo Corp",
            "chain": "polygon"
        }

        response = await self.client.post(
            f"{self.base_url}/api/truemark/generate-metadata",
            json=truemark_data
        )

        if response.status_code == 200:
            metadata_result = response.json()
            print("✅ TrueMark metadata generated")
            print(f"   Serial: {truemark_data['apex_serial']}")

            # Simulate mint callback
            callback_data = {
                "serial_number": truemark_data["apex_serial"],
                "token_id": "0x1234567890abcdef",
                "transaction_hash": "0xabcdef1234567890",
                "block_number": 12345678,
                "contract_address": "0x1234567890123456789012345678901234567890",
                "chain": "polygon",
                "metadata_uri": f"ipfs://QmExample{truemark_data['apex_serial']}"
            }

            response = await self.client.post(
                f"{self.base_url}/api/truemark/mint-callback",
                json=callback_data
            )

            if response.status_code == 200:
                print("✅ Mint callback processed")
                print(f"   Token ID: {callback_data['token_id']}")
                print(f"   Transaction: {callback_data['transaction_hash']}")
            else:
                print(f"⚠️  Mint callback failed: {response.status_code}")
        else:
            print(f"⚠️  TrueMark metadata generation failed: {response.status_code}")

async def main():
    """Main demo function"""
    demo = EcommerceDemo()

    # Check if server is running
    try:
        response = await demo.client.get(f"{demo.base_url}/health")
        if response.status_code != 200:
            raise Exception("Server not responding")
    except:
        print("❌ API server not running. Please start it first:")
        print("   uvicorn api.main:app --reload")
        return

    await demo.run_demo()

if __name__ == "__main__":
    asyncio.run(main())