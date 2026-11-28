// static/js/marketplace.js
/**
 * APEX Protocol Elite X - Marketplace Frontend JavaScript
 * Complete e-commerce functionality with authentication, cart, and Stripe payments
 */

class MarketplaceApp {
    constructor() {
        this.currentUser = null;
        this.cart = [];
        this.stripe = null;
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.checkAuthStatus();
        this.loadProducts();
        this.initStripe();
    }

    setupEventListeners() {
        // Auth buttons
        document.getElementById('login-btn')?.addEventListener('click', () => this.showAuthModal('login'));
        document.getElementById('register-btn')?.addEventListener('click', () => this.showAuthModal('register'));
        document.getElementById('logout-btn')?.addEventListener('click', this.logout.bind(this));

        // Auth modal
        document.getElementById('close-auth-modal')?.addEventListener('click', () => this.hideAuthModal());
        document.getElementById('switch-to-register')?.addEventListener('click', () => this.switchAuthForm('register'));
        document.getElementById('switch-to-login')?.addEventListener('click', () => this.switchAuthForm('login'));

        // Auth forms
        document.getElementById('login-form-element')?.addEventListener('submit', this.handleLogin.bind(this));
        document.getElementById('register-form-element')?.addEventListener('submit', this.handleRegister.bind(this));

        // Cart
        document.getElementById('cart-btn')?.addEventListener('click', () => this.toggleCart());
        document.getElementById('close-cart')?.addEventListener('click', () => this.hideCart());
        document.getElementById('checkout-btn')?.addEventListener('click', this.handleCheckout.bind(this));

        // Checkout modal
        document.getElementById('close-checkout-modal')?.addEventListener('click', () => this.hideCheckoutModal());
    }

    initStripe() {
        // Initialize Stripe (you'll need to add your publishable key)
        this.stripe = Stripe('pk_test_your_stripe_publishable_key_here');
    }

    async checkAuthStatus() {
        const token = localStorage.getItem('access_token');
        if (token) {
            try {
                const response = await this.apiCall('/api/auth/verify');
                if (response.valid) {
                    this.currentUser = { email: response.user };
                    this.showUserInterface();
                    this.loadCart();
                }
            } catch (error) {
                localStorage.removeItem('access_token');
                this.showGuestInterface();
            }
        } else {
            this.showGuestInterface();
        }
    }

    showUserInterface() {
        document.getElementById('auth-buttons').style.display = 'none';
        document.getElementById('user-menu').style.display = 'flex';
        document.getElementById('user-email').textContent = this.currentUser.email;
    }

    showGuestInterface() {
        document.getElementById('auth-buttons').style.display = 'flex';
        document.getElementById('user-menu').style.display = 'none';
    }

    showAuthModal(mode) {
        const modal = document.getElementById('auth-modal');
        const loginForm = document.getElementById('login-form');
        const registerForm = document.getElementById('register-form');

        modal.style.display = 'flex';

        if (mode === 'login') {
            loginForm.style.display = 'block';
            registerForm.style.display = 'none';
        } else {
            loginForm.style.display = 'none';
            registerForm.style.display = 'block';
        }
    }

    hideAuthModal() {
        document.getElementById('auth-modal').style.display = 'none';
    }

    switchAuthForm(mode) {
        const loginForm = document.getElementById('login-form');
        const registerForm = document.getElementById('register-form');

        if (mode === 'register') {
            loginForm.style.display = 'none';
            registerForm.style.display = 'block';
        } else {
            loginForm.style.display = 'block';
            registerForm.style.display = 'none';
        }
    }

    async handleLogin(event) {
        event.preventDefault();

        const email = document.getElementById('login-email').value;
        const password = document.getElementById('login-password').value;

        try {
            const response = await this.apiCall('/api/auth/login', 'POST', { email, password });

            localStorage.setItem('access_token', response.access_token);
            this.currentUser = { email };
            this.showUserInterface();
            this.hideAuthModal();
            this.loadCart();
            this.showMessage('Login successful!', 'success');
        } catch (error) {
            this.showMessage('Login failed: ' + error.message, 'error');
        }
    }

    async handleRegister(event) {
        event.preventDefault();

        const email = document.getElementById('register-email').value;
        const password = document.getElementById('register-password').value;
        const confirmPassword = document.getElementById('register-confirm-password').value;

        if (password !== confirmPassword) {
            this.showMessage('Passwords do not match', 'error');
            return;
        }

        try {
            await this.apiCall('/api/auth/register', 'POST', { email, password });

            this.showMessage('Registration successful! Please login.', 'success');
            this.switchAuthForm('login');
        } catch (error) {
            this.showMessage('Registration failed: ' + error.message, 'error');
        }
    }

    logout() {
        localStorage.removeItem('access_token');
        this.currentUser = null;
        this.cart = [];
        this.showGuestInterface();
        this.hideCart();
        this.showMessage('Logged out successfully', 'success');
    }

    async loadProducts() {
        try {
            const products = await this.apiCall('/api/products/');
            this.renderProducts(products);
        } catch (error) {
            console.error('Failed to load products:', error);
        }
    }

    renderProducts(products) {
        const grid = document.getElementById('products-grid');
        grid.innerHTML = '';

        products.forEach(product => {
            const productCard = document.createElement('div');
            productCard.className = 'bg-white rounded-lg shadow-md p-6';
            productCard.innerHTML = `
                <img src="${product.image_url || '/static/images/placeholder.png'}" alt="${product.name}"
                     class="w-full h-48 object-cover rounded-md mb-4">
                <h3 class="text-lg font-semibold text-gray-900 mb-2">${product.name}</h3>
                <p class="text-gray-600 text-sm mb-4">${product.description}</p>
                <div class="flex justify-between items-center">
                    <span class="text-2xl font-bold text-blue-600">$${product.price.toFixed(2)}</span>
                    <button class="add-to-cart-btn bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700"
                            data-product-id="${product.id}">
                        Add to Cart
                    </button>
                </div>
            `;

            productCard.querySelector('.add-to-cart-btn').addEventListener('click', () => {
                this.addToCart(product.id);
            });

            grid.appendChild(productCard);
        });
    }

    async addToCart(productId) {
        if (!this.currentUser) {
            this.showMessage('Please login to add items to cart', 'error');
            this.showAuthModal('login');
            return;
        }

        try {
            await this.apiCall('/api/cart/add', 'POST', { product_id: productId, quantity: 1 });
            this.loadCart();
            this.showMessage('Item added to cart!', 'success');
        } catch (error) {
            this.showMessage('Failed to add item to cart', 'error');
        }
    }

    async loadCart() {
        if (!this.currentUser) return;

        try {
            const cartData = await this.apiCall('/api/cart/');
            this.cart = cartData.items;
            this.updateCartUI(cartData);
        } catch (error) {
            console.error('Failed to load cart:', error);
        }
    }

    updateCartUI(cartData) {
        const cartCount = document.getElementById('cart-count');
        const cartItems = document.getElementById('cart-items');
        const cartTotal = document.getElementById('total-amount');
        const checkoutBtn = document.getElementById('checkout-btn');

        cartCount.textContent = cartData.total_items;
        cartCount.style.display = cartData.total_items > 0 ? 'flex' : 'none';

        cartItems.innerHTML = '';
        cartData.items.forEach(item => {
            const itemElement = document.createElement('div');
            itemElement.className = 'flex justify-between items-center py-2 border-b';
            itemElement.innerHTML = `
                <div class="flex-1">
                    <h4 class="font-semibold">${item.product_name}</h4>
                    <p class="text-sm text-gray-600">$${item.product_price.toFixed(2)} × ${item.quantity}</p>
                </div>
                <div class="text-right">
                    <p class="font-semibold">$${item.total_price.toFixed(2)}</p>
                    <button class="text-red-600 hover:text-red-800 text-sm" data-item-id="${item.id}">Remove</button>
                </div>
            `;

            itemElement.querySelector('.text-red-600').addEventListener('click', () => {
                this.removeFromCart(item.id);
            });

            cartItems.appendChild(itemElement);
        });

        cartTotal.textContent = `$${cartData.total_amount.toFixed(2)}`;
        checkoutBtn.disabled = cartData.total_items === 0;
    }

    async removeFromCart(itemId) {
        try {
            await this.apiCall(`/api/cart/${itemId}`, 'DELETE');
            this.loadCart();
        } catch (error) {
            this.showMessage('Failed to remove item', 'error');
        }
    }

    toggleCart() {
        const cartSidebar = document.getElementById('cart-sidebar');
        cartSidebar.classList.toggle('translate-x-full');
    }

    hideCart() {
        document.getElementById('cart-sidebar').classList.add('translate-x-full');
    }

    async handleCheckout() {
        if (this.cart.length === 0) return;

        const totalAmount = this.cart.reduce((sum, item) => sum + item.total_price, 0);

        try {
            // Create payment intent
            const paymentIntent = await this.apiCall('/api/checkout/create-payment-intent', 'POST', {
                amount: totalAmount,
                currency: 'usd'
            });

            // Show checkout modal with Stripe elements
            this.showCheckoutModal(paymentIntent, totalAmount);
        } catch (error) {
            this.showMessage('Failed to initiate checkout', 'error');
        }
    }

    showCheckoutModal(paymentIntent, amount) {
        const modal = document.getElementById('checkout-modal');
        const content = document.getElementById('checkout-content');

        content.innerHTML = `
            <div class="space-y-6">
                <div class="border-b pb-4">
                    <h3 class="text-lg font-semibold mb-4">Order Summary</h3>
                    <div class="space-y-2">
                        ${this.cart.map(item => `
                            <div class="flex justify-between">
                                <span>${item.product_name} × ${item.quantity}</span>
                                <span>$${item.total_price.toFixed(2)}</span>
                            </div>
                        `).join('')}
                    </div>
                    <div class="flex justify-between font-semibold text-lg mt-4 pt-4 border-t">
                        <span>Total:</span>
                        <span>$${amount.toFixed(2)}</span>
                    </div>
                </div>

                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-2">Card Information</label>
                    <div id="card-element" class="border border-gray-300 rounded-md p-3"></div>
                    <div id="card-errors" class="text-red-600 text-sm mt-2"></div>
                </div>

                <div class="flex space-x-4">
                    <button id="confirm-payment-btn" class="flex-1 bg-blue-600 text-white py-3 rounded-md hover:bg-blue-700 disabled:opacity-50">
                        Complete Payment
                    </button>
                    <button id="cancel-checkout-btn" class="flex-1 bg-gray-300 text-gray-700 py-3 rounded-md hover:bg-gray-400">
                        Cancel
                    </button>
                </div>
            </div>
        `;

        modal.style.display = 'flex';

        // Setup Stripe Elements
        const elements = this.stripe.elements();
        const cardElement = elements.create('card');
        cardElement.mount('#card-element');

        // Handle payment confirmation
        document.getElementById('confirm-payment-btn').addEventListener('click', async () => {
            const confirmBtn = document.getElementById('confirm-payment-btn');
            confirmBtn.disabled = true;
            confirmBtn.textContent = 'Processing...';

            try {
                const { error, paymentIntent: confirmedPaymentIntent } = await this.stripe.confirmCardPayment(
                    paymentIntent.client_secret,
                    {
                        payment_method: {
                            card: cardElement,
                        }
                    }
                );

                if (error) {
                    document.getElementById('card-errors').textContent = error.message;
                    confirmBtn.disabled = false;
                    confirmBtn.textContent = 'Complete Payment';
                } else if (confirmedPaymentIntent.status === 'succeeded') {
                    // Create order
                    await this.apiCall('/api/checkout/create-order', 'POST', {
                        payment_intent_id: confirmedPaymentIntent.id
                    });

                    this.hideCheckoutModal();
                    this.loadCart(); // This will clear the cart
                    this.showMessage('Payment successful! Your order has been processed.', 'success');
                }
            } catch (error) {
                document.getElementById('card-errors').textContent = 'Payment failed. Please try again.';
                confirmBtn.disabled = false;
                confirmBtn.textContent = 'Complete Payment';
            }
        });

        document.getElementById('cancel-checkout-btn').addEventListener('click', () => {
            this.hideCheckoutModal();
        });
    }

    hideCheckoutModal() {
        document.getElementById('checkout-modal').style.display = 'none';
    }

    async apiCall(endpoint, method = 'GET', data = null) {
        const token = localStorage.getItem('access_token');
        const headers = {
            'Content-Type': 'application/json',
        };

        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        const config = {
            method,
            headers,
        };

        if (data) {
            config.body = JSON.stringify(data);
        }

        const response = await fetch(endpoint, config);

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({ message: 'Network error' }));
            throw new Error(errorData.detail || errorData.message || 'API call failed');
        }

        return await response.json();
    }

    showMessage(message, type = 'info') {
        // Simple alert for now - could be enhanced with toast notifications
        alert(message);
    }
}

// Initialize the app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.marketplaceApp = new MarketplaceApp();
});