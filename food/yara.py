import os
import json
from flask import Flask, render_template_string

app = Flask(__name__)

# --- Menu Data Structure (Naira) ---
MENU_ITEMS = [
    {"category": "Main Dishes", "items": [
        {"name": "Shawarma (Small)", "price": 3500},
        {"name": "Shawarma (Large)", "price": 4000},
        {"name": "Chicken Piece", "price": 1000},
        {"name": "Jollof Rice (Small Scoop)", "price": 200},
        {"name": "Jollof Rice (Large Scoop)", "price": 500},
        {"name": "Fried Rice (Small Scoop)", "price": 200},
        {"name": "Fried Rice (Large Scoop)", "price": 500},
        {"name": "Stir Fry Spaghetti (Scoop)", "price": 700},
    ]},
    {"category": "Snacks & Sides", "items": [
        {"name": "Chicken Pie", "price": 700},
        {"name": "Meat Pie", "price": 500},
        {"name": "Doughnut", "price": 500},
        {"name": "Sausage Roll (Small)", "price": 500},
        {"name": "Sausage Roll (Large)", "price": 700},
    ]},
]

ACCOUNT_DETAILS = {
    "bank": "Opay",
    "account_name": "Oluwayarasimi Testimony Adeyemi.",
    "account_number": "8169123431",
}

def get_html_content(menu_json, account_json):
    """
    Returns the complete HTML structure with embedded data.
    """
    return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Yara's Bite Kitchen - Order & Feedback</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@100..900&display=swap');
        body {{
            font-family: 'Inter', sans-serif;
            background-color: #f3ff6;
        }}
        /* Hide number input arrows for cleaner UI */
        input[type="number"]::-webkit-outer-spin-button,
        input[type="number"]::-webkit-inner-spin-button {{
            -webkit-appearance: none;
            margin: 0;
        }}
        input[type="number"] {{
            -moz-appearance: textfield;
        }}
        /* Responsive scrollable table on mobile */
        .responsive-table {{
            display: block;
            width: 100%;
            overflow-x: auto;
            -webkit-overflow-scrolling: touch;
        }}
        .responsive-table table {{
            width: 100%;
            min-width: 500px;
        }}
    </style>
    <script type="module">
        // --- Firebase Imports ---
        import {{ initializeApp }} from "https://www.gstatic.com/firebasejs/11.6.1/firebase-app.js";
        import {{ getAuth, signInAnonymously, signInWithCustomToken, onAuthStateChanged }} from "https://www.gstatic.com/firebasejs/11.6.1/firebase-auth.js";
        import {{ getFirestore, collection, addDoc, onSnapshot, query, doc, updateDoc, setLogLevel }} from "https://www.gstatic.com/firebasejs/11.6.1/firebase-firestore.js";

        // Global variables provided by the environment (MUST BE USED)
        const appId = typeof __app_id !== 'undefined' ? __app_id : 'default-app-id';
        const firebaseConfig = typeof __firebase_config !== 'undefined' ? JSON.parse(__firebase_config) : null;
        const initialAuthToken = typeof __initial_auth_token !== 'undefined' ? __initial_auth_token : null;

        let db, auth, userId;
        let isAuthReady = false;
        let isFirebaseInitialized = false;

        // Menu Data (Safely Embedded from Python)
        const MENU_DATA = {menu_json};
        const ACCOUNT_DETAILS = {account_json};

        // --- Utility Functions ---
        function formatNaira(amount) {{
            // Corrected template literal interpolation syntax for localized display
            return `₦${{amount.toLocaleString()}}`;
        }}

        function getPublicCollectionRef(collectionName) {{
            if (!isFirebaseInitialized) {{
                console.error("Firebase not initialized. Cannot access database.");
                return null;
            }}
            return collection(db, `artifacts/${{appId}}/public/data/${{collectionName}}`);
        }}

        function showMessage(message, type = 'success') {{
            const notification = document.getElementById('notification-box');
            notification.innerHTML = `<div class="p-3 mb-4 rounded-lg text-sm \
                ${{type === 'success' ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}}">
                ${{message}}
            </div>`;
            setTimeout(() => notification.innerHTML = '', 5000);
        }}

        // --- Firebase Initialization and Auth ---
        window.onload = async () => {{
            const appContainer = document.getElementById('app-container');
            const userIdDisplay = document.getElementById('userIdDisplay');
            
            if (!firebaseConfig) {{
                // Show the database disabled message prominently
                const warningMessage = '<div class="text-center p-8 bg-red-100 border border-red-400 text-red-700 rounded-lg">Database Disabled: Firebase config is missing. Ordering, status, feedback, and admin functions are inactive.</div>';
                appContainer.insertAdjacentHTML('beforebegin', warningMessage);
                userIdDisplay.textContent = 'DB Disabled';
                initApp(); // Initialize UI without Firebase
                return;
            }}

            // If config is present, proceed with Firebase initialization
            isFirebaseInitialized = true;
            setLogLevel('Debug');
            const app = initializeApp(firebaseConfig);
            db = getFirestore(app);
            auth = getAuth(app);

            onAuthStateChanged(auth, async (user) => {{
                if (user) {{
                    userId = user.uid;
                }} else {{
                    // Handle sign in if token is available, otherwise anonymous
                    try {{
                        if (initialAuthToken) {{
                            await signInWithCustomToken(auth, initialAuthToken);
                        }} else {{
                            await signInAnonymously(auth);
                        }}
                        userId = auth.currentUser.uid;
                    }} catch (error) {{
                        console.error("Authentication error:", error);
                        // Fallback user ID if anonymous sign-in fails
                        userId = auth.currentUser?.uid || crypto.randomUUID(); 
                    }}
                }}

                isAuthReady = true;
                console.log("Auth Ready. User ID:", userId);

                // Initialize UI components after auth is ready
                initApp();
            }});
        }};

        // --- App Initialization (Main Logic) ---
        function initApp() {{
            setupNavigation();
            renderMenu();

            // Only proceed with database listeners if Firebase is initialized
            if (isFirebaseInitialized) {{
                // Start listening for data streams for Admin view
                if (document.getElementById('admin-container')) {{
                    listenForOrders();
                    listenForFeedback();
                }}
            }} else {{
                // Disable all Firebase related forms and show warnings
                const formsToDisable = ['submit-order-form', 'check-status-form', 'submit-feedback-form'];
                formsToDisable.forEach(formId => {{
                    const form = document.getElementById(formId);
                    if (form) form.onsubmit = (e) => {{ e.preventDefault(); showMessage('Cannot perform action: Database is disabled.', 'error'); }};
                }});
                
                // Update admin panel content
                const adminContainer = document.getElementById('admin-container');
                if (adminContainer) {{
                    adminContainer.innerHTML = '<h2 class="text-3xl font-extrabold text-gray-900 mb-6 border-b pb-2">Admin Panel (Owner View)</h2><p class="text-center p-8 bg-red-100 text-red-700 rounded-lg">Admin functions are disabled because the database is not configured.</p>';
                }}
            }}
            
            document.getElementById('userIdDisplay').textContent = isFirebaseInitialized ? `Your ID: ${{userId}}` : `Your ID: N/A`;
            updateOrderSummary();
            
            // Automatically check status if we land on the status page with a saved ID
            const savedOrderId = localStorage.getItem('lastOrderId');
            if (savedOrderId && document.getElementById('status-container') && !document.getElementById('status-container').classList.contains('hidden')) {{
                if (isFirebaseInitialized) {{
                    checkOrderStatus(savedOrderId);
                }}
            }}
        }}

        // --- Navigation ---
        let currentPage = 'menu';

        function setupNavigation() {{
            const navLinks = document.querySelectorAll('.nav-link');
            navLinks.forEach(link => {{
                link.addEventListener('click', (e) => {{
                    e.preventDefault();
                    currentPage = e.target.getAttribute('data-page');
                    updateUI();
                }});
            }});
        }}

        function updateUI() {{
            document.querySelectorAll('.page-container').forEach(container => {{
                container.classList.add('hidden');
            }});
            document.getElementById(`${{currentPage}}-container`).classList.remove('hidden');

            document.querySelectorAll('.nav-link').forEach(link => {{
                if (link.getAttribute('data-page') === currentPage) {{
                    link.classList.add('bg-yellow-600', 'text-white');
                    link.classList.remove('text-gray-300', 'hover:bg-gray-700', 'hover:text-white', 'hover:bg-yellow-500');
                }} else {{
                    link.classList.remove('bg-yellow-600', 'text-white');
                    link.classList.add('text-gray-300', 'hover:bg-yellow-500', 'hover:text-white');
                }}
            }});
            
            // Special handling for the Status page to check the last order automatically
            if (currentPage === 'status' && isFirebaseInitialized) {{
                 const savedOrderId = localStorage.getItem('lastOrderId');
                 if (savedOrderId) {{
                    checkOrderStatus(savedOrderId);
                 }}
            }}
        }}

        // --- Menu & Ordering ---
        const orderItems = [];

        function renderMenu() {{
            const menuContainer = document.getElementById('menu-list');
            menuContainer.innerHTML = '';
            
            MENU_DATA.forEach(categoryData => {{
                const categoryDiv = document.createElement('div');
                categoryDiv.className = 'mb-6';
                categoryDiv.innerHTML = `<h2 class="text-2xl font-bold mb-3 text-yellow-700 border-b-2 border-yellow-300 pb-1">${{categoryData.category}}</h2>`;

                categoryData.items.forEach(item => {{
                    const itemDiv = document.createElement('div');
                    itemDiv.className = 'flex justify-between items-center bg-white p-3 rounded-xl shadow-md mb-3 hover:shadow-lg transition duration-150 transform hover:scale-[1.01]';
                    itemDiv.innerHTML = `
                        <div class="flex-grow">
                            <p class="text-lg font-semibold text-gray-900">${{item.name}}</p>
                            <p class="text-sm text-gray-500 font-mono">${{formatNaira(item.price)}}</p>
                        </div>
                        <button data-name="${{item.name}}" data-price="${{item.price}}" 
                                class="add-to-cart bg-yellow-500 hover:bg-yellow-600 text-white font-bold py-2 px-5 rounded-lg text-sm transition duration-150 transform hover:scale-105 shadow-md">
                            Add to Order
                        </button>
                    `;
                    categoryDiv.appendChild(itemDiv);
                }});
                menuContainer.appendChild(categoryDiv);
            }});

            document.querySelectorAll('.add-to-cart').forEach(button => {{
                button.addEventListener('click', (e) => {{
                    const name = e.target.getAttribute('data-name');
                    const price = parseInt(e.target.getAttribute('data-price'));
                    addItemToOrder(name, price);
                }});
            }});
        }}

        function addItemToOrder(name, price) {{
            const existingItem = orderItems.find(item => item.name === name);
            if (existingItem) {{
                existingItem.quantity += 1;
            }} else {{
                orderItems.push({{ name, price, quantity: 1 }});
            }}
            updateOrderSummary();
            showMessage(`${{name}} added to order.`, 'success');
        }}

        function updateOrderSummary() {{
            const summaryBody = document.getElementById('order-summary-body');
            const totalSpan = document.getElementById('order-total');
            let total = 0;

            if (orderItems.length === 0) {{
                summaryBody.innerHTML = '<tr><td colspan="4" class="text-center py-6 text-gray-500 bg-white rounded-b-lg">Your order is empty. Please select items from the menu.</td></tr>';
                totalSpan.textContent = formatNaira(0);
                document.getElementById('submit-order-btn').disabled = true;
                return;
            }}

            document.getElementById('submit-order-btn').disabled = false;
            
            summaryBody.innerHTML = orderItems.map((item, index) => {{
                const subtotal = item.price * item.quantity;
                total += subtotal;
                return `
                    <tr class="border-b hover:bg-gray-50 transition duration-100">
                        <td class="p-3 text-left font-medium text-gray-700">${{item.name}}</td>
                        <td class="p-3 text-right font-mono">${{formatNaira(item.price)}}</td>
                        <td class="p-3 text-center">
                            <input type="number" min="0" value="${{item.quantity}}" data-index="${{index}}" 
                                class="w-16 text-center border border-gray-300 rounded-lg p-1 quantity-input focus:border-yellow-500 focus:ring-yellow-500 shadow-inner">
                        </td>
                        <td class="p-3 text-right font-bold text-gray-800">${{formatNaira(subtotal)}}</td>
                    </tr>
                `;
            }}).join('');

            totalSpan.textContent = formatNaira(total);

            // Re-attach listeners for dynamically created inputs
            document.querySelectorAll('.quantity-input').forEach(input => {{
                input.addEventListener('change', (e) => {{
                    const index = parseInt(e.target.getAttribute('data-index'));
                    const newQuantity = parseInt(e.target.value);
                    
                    if (newQuantity <= 0 || isNaN(newQuantity)) {{
                        // Auto-remove item if quantity is zero or less
                        const removedItemName = orderItems[index].name;
                        orderItems.splice(index, 1);
                        showMessage(`${{removedItemName}} removed from order.`, 'success');
                    }} else {{
                        orderItems[index].quantity = newQuantity;
                    }}
                    updateOrderSummary();
                }});
            }});
        }}
        
        document.getElementById('submit-order-form').addEventListener('submit', async (e) => {{
            e.preventDefault();

            if (!isFirebaseInitialized) {{ showMessage('Cannot place order: Database is disabled.', 'error'); return; }}
            if (!isAuthReady) {{ showMessage('Authentication not ready. Please wait a moment.', 'error'); return; }}
            if (orderItems.length === 0) {{ showMessage('Please add items to your order first.', 'error'); return; }}

            const name = document.getElementById('customer-name').value.trim();
            const address = document.getElementById('customer-address').value.trim();
            const phone = document.getElementById('customer-phone').value.trim();
            const total = orderItems.reduce((sum, item) => sum + (item.price * item.quantity), 0);
            
            if (!name || !address || !phone) {{ showMessage('Please fill in your name, address, and phone number.', 'error'); return; }}
            
            const ordersRef = getPublicCollectionRef('orders');
            if (!ordersRef) {{ showMessage('Database connection failed.', 'error'); return; }}

            const order = {{
                customerName: name,
                customerAddress: address,
                customerPhone: phone,
                items: orderItems.map(item => ({{...item}})), // Deep copy
                total: total,
                status: 'Pending Review', // Initial status
                ownerReply: `Hello ${{name}}, your order has been received! We are reviewing the details now. Please check back here for payment instructions and confirmation.`,
                createdAt: new Date().getTime(),
                customerId: userId,
            }};

            try {{
                const docRef = await addDoc(ordersRef, order);
                localStorage.setItem('lastOrderId', docRef.id);
                showMessage(`Order successfully placed! Your Order ID is: ${{docRef.id}}. Check the 'Order Status' tab for updates.`, 'success');
                
                // Reset form and cart
                orderItems.length = 0; 
                updateOrderSummary();
                e.target.querySelector('#customer-name').value = '';
                e.target.querySelector('#customer-phone').value = '';
                e.target.querySelector('#customer-address').value = '';

                // Switch to status view and check the new order
                checkOrderStatus(docRef.id);
                currentPage = 'status';
                updateUI();
                
            }} catch (e) {{
                console.error("Error adding document: ", e);
                showMessage('An error occurred while placing your order. Please try again.', 'error');
            }}
        }});
        
        // --- Order Status ---
        function checkOrderStatus(orderId) {{
             if (!isFirebaseInitialized || !isAuthReady || !userId) {{ 
                 document.getElementById('status-details').innerHTML = '<p class="text-center p-4 text-red-500">Database not available or authentication pending.</p>';
                 return; 
             }}

             const statusContainer = document.getElementById('status-details');
             statusContainer.innerHTML = '<p class="text-center p-4 text-gray-500">Loading order status...</p>';
             document.getElementById('status-id-input').value = orderId;

             const ordersRef = getPublicCollectionRef('orders');
             if (!ordersRef) {{ return; }}
             
             const orderRef = doc(ordersRef, orderId);
             
             // Use onSnapshot for real-time updates of the order status
             onSnapshot(orderRef, (docSnap) => {{
                 if (docSnap.exists() && docSnap.data().customerId === userId) {{
                     const order = docSnap.data();
                     const statusText = order.status;
                     let statusColor, statusBg;
                     
                     if (statusText === 'Confirmed') {{
                         statusColor = 'text-green-800';
                         statusBg = 'bg-green-200';
                     }} else if (statusText === 'Pending Review') {{
                         statusColor = 'text-yellow-800';
                         statusBg = 'bg-yellow-200';
                     }} else if (statusText === 'Rejected') {{
                         statusColor = 'text-red-800';
                         statusBg = 'bg-red-200';
                     }} else {{
                         statusColor = 'text-gray-800'; 
                         statusBg = 'bg-gray-200'; // Completed/Other
                     }}
                     
                     statusContainer.innerHTML = `
                         <h3 class="text-xl font-bold mb-4 text-gray-800">Order ID: <span class="text-yellow-600">${{docSnap.id}}</span></h3>
                         <div class="p-4 rounded-xl shadow-lg mb-6 flex items-center justify-between ${{statusBg}} text-white">
                             <p class="font-bold text-gray-900 ${{statusColor}}">Current Status:</p>
                             <p class="font-extrabold text-2xl px-4 py-1 rounded-full text-white ${{statusBg.replace('-200', '-600')}}">${{statusText}}</p>
                         </div>

                         <div class="bg-blue-50 p-4 rounded-xl shadow-inner mb-6">
                             <h4 class="font-bold text-blue-700 mb-2 border-b border-blue-200 pb-1">Owner Reply / Instructions:</h4>
                             <p class="text-blue-900 whitespace-pre-wrap">${{order.ownerReply}}</p>
                             ${{statusText === 'Confirmed' ? 
                                 `<p class="mt-3 font-semibold text-green-700 p-2 bg-green-100 rounded-lg">✅ **ACTION REQUIRED:** Please follow the payment instructions above to finalize your order!</p>` : ''
                             }}
                         </div>
                         
                         <h4 class="text-lg font-semibold mb-3 border-b pb-1">Order Details: (Total: ${{formatNaira(order.total)}})</h4>
                         <ul class="list-disc list-inside bg-gray-50 p-4 rounded-xl shadow-md">
                             ${{order.items.map(item => `<li>${{item.quantity}} x ${{item.name}} (${{formatNaira(item.price)}} each)</li>`).join('')}}
                         </ul>
                     `;
                 }} else {{
                     statusContainer.innerHTML = '<p class="text-center p-4 text-red-500">Order not found or does not belong to your user ID. Please double-check the ID or try placing a new order.</p>';
                     localStorage.removeItem('lastOrderId');
                 }}
             }}, (error) => {{
                 console.error("Error reading order status:", error);
                 statusContainer.innerHTML = '<p class="text-center p-4 text-red-500">Could not connect to the database to check status.</p>';
             }});
        }}
        
        document.getElementById('check-status-form').addEventListener('submit', (e) => {{
            e.preventDefault();
            if (!isFirebaseInitialized) {{ showMessage('Cannot check status: Database is disabled.', 'error'); return; }}
            
            const orderId = document.getElementById('status-id-input').value.trim();
            if (orderId) {{
                localStorage.setItem('lastOrderId', orderId); // Save for future visits
                checkOrderStatus(orderId);
            }} else {{
                showMessage('Please enter an Order ID.', 'error');
            }}
        }});

        // --- Feedback ---
        document.getElementById('submit-feedback-form').addEventListener('submit', async (e) => {{
            e.preventDefault();

            if (!isFirebaseInitialized) {{ showMessage('Cannot submit feedback: Database is disabled.', 'error'); return; }}
            if (!isAuthReady) {{ showMessage('Authentication not ready. Please wait a moment.', 'error'); return; }}

            const name = document.getElementById('feedback-name').value.trim();
            const message = document.getElementById('feedback-message').value.trim();

            if (!name || !message) {{ showMessage('Please fill in both your name and feedback.', 'error'); return; }}
            
            const feedbackRef = getPublicCollectionRef('feedback');
            if (!feedbackRef) {{ showMessage('Database connection failed.', 'error'); return; }}

            const feedback = {{
                customerName: name,
                message: message,
                createdAt: new Date().getTime(),
                customerId: userId,
            }};

            try {{
                await addDoc(feedbackRef, feedback);
                showMessage('Thank you for your feedback! It has been submitted.', 'success');
                e.target.reset();
            }} catch (e) {{
                console.error("Error adding document: ", e);
                showMessage('An error occurred while submitting feedback.', 'error');
            }}
        }});
        
        // --- Admin Panel (Owner View) ---
        let ordersData = [];
        let feedbackData = [];

        function listenForOrders() {{
            if (!isFirebaseInitialized || !isAuthReady) {{ return; }}
            
            const ordersRef = getPublicCollectionRef('orders');
            if (!ordersRef) {{ return; }}

            // Note: Cannot use orderBy in query without indexing, sort client-side instead.
            onSnapshot(query(ordersRef), (snapshot) => {{
                ordersData = snapshot.docs.map(doc => ({{ id: doc.id, ...doc.data() }}));
                renderOrdersAdmin();
            }}, (error) => {{
                console.error("Error listening to orders:", error);
            }});
        }}

        function listenForFeedback() {{
            if (!isFirebaseInitialized || !isAuthReady) {{ return; }}
            
            const feedbackRef = getPublicCollectionRef('feedback');
            if (!feedbackRef) {{ return; }}

            onSnapshot(query(feedbackRef), (snapshot) => {{
                feedbackData = snapshot.docs.map(doc => ({{ id: doc.id, ...doc.data() }}));
                renderFeedbackAdmin();
            }}, (error) => {{
                console.error("Error listening to feedback:", error);
            }});
        }}

        function renderOrdersAdmin() {{
            const container = document.getElementById('admin-orders-list');
            // Sort by creation time, newest first
            const sortedOrders = ordersData.sort((a, b) => b.createdAt - a.createdAt);
            
            // Notification count logic
            const newOrdersCount = sortedOrders.filter(o => o.status === 'Pending Review').length;
            const notificationBadge = document.getElementById('admin-notification-badge');
            if (notificationBadge) {{
                 notificationBadge.textContent = newOrdersCount > 0 ? newOrdersCount : '';
                 notificationBadge.classList.toggle('hidden', newOrdersCount === 0);
            }}

            container.innerHTML = sortedOrders.map(order => {{
                const statusBorder = order.status === 'Confirmed' ? 'border-green-600' : 
                                     order.status === 'Pending Review' ? 'border-yellow-600' : 'border-gray-600';
                const statusBg = order.status === 'Confirmed' ? 'bg-green-100' : 
                                 order.status === 'Pending Review' ? 'bg-yellow-100' : 'bg-gray-100';

                const date = new Date(order.createdAt).toLocaleString();
                
                return `
                    <div class="p-4 rounded-xl shadow-lg mb-6 border-l-4 ${{statusBorder}} ${{statusBg}}">
                        <div class="flex justify-between items-center mb-2">
                            <h4 class="font-bold text-lg text-gray-900">Order ID: <span class="text-yellow-700">${{order.id.substring(0, 8)}}...</span></h4>
                            <span class="px-3 py-1 text-xs font-semibold rounded-full text-white ${{statusBorder.replace('border', 'bg')}}">${{order.status}}</span>
                        </div>
                        <p class="text-sm mb-1">Customer: <span class="font-medium">${{order.customerName}}</span> (User: ${{order.customerId.substring(0, 8)}}...)</p>
                        <p class="text-sm mb-1">Phone: <span class="font-medium">${{order.customerPhone}}</span></p>
                        <p class="text-xs text-gray-500 mb-1">Placed: ${{date}}</p>
                        <p class="text-lg font-extrabold mb-3 mt-2 text-red-600">Total: ${{formatNaira(order.total)}}</p>

                        <details class="mb-3 p-3 bg-white rounded-lg shadow-inner">
                            <summary class="font-semibold text-gray-700 cursor-pointer text-sm">Details (Address: ${{order.customerAddress}})</summary>
                            <ul class="list-disc list-inside ml-4 mt-2 text-sm text-gray-600">
                                ${{order.items.map(item => `<li>${{item.quantity}} x ${{item.name}} (${{formatNaira(item.price)}} each)</li>`).join('')}}
                            </ul>
                        </details>
                        
                        <p class="font-semibold text-sm mb-1 text-blue-700 border-t pt-2 mt-2">Owner Reply (Instructions to Customer):</p>
                        <textarea id="reply-${{order.id}}" rows="4" class="w-full p-2 border border-gray-300 rounded-lg text-sm mb-2 focus:ring-yellow-500" 
                            placeholder="Enter the account number (${{ACCOUNT_DETAILS.account_number}}) and any specific payment/delivery details here. This message goes directly to the customer's status page.">${{order.ownerReply}}</textarea>

                        <div class="flex flex-wrap gap-2 pt-2">
                            <button onclick="updateOrderStatus('${{order.id}}', 'Confirmed')" class="bg-green-600 text-white text-sm px-3 py-1 rounded-lg hover:bg-green-700 transition shadow-md flex-1 min-w-[120px]">Confirm Order</button>
                            <button onclick="updateOrderStatus('${{order.id}}', 'Completed')" class="bg-blue-600 text-white text-sm px-3 py-1 rounded-lg hover:bg-blue-700 transition shadow-md flex-1 min-w-[120px]">Mark Completed</button>
                            <button onclick="updateOrderStatus('${{order.id}}', 'Rejected')" class="bg-red-600 text-white text-sm px-3 py-1 rounded-lg hover:bg-red-700 transition shadow-md flex-1 min-w-[120px]">Reject</button>
                        </div>
                    </div>
                `;
            }}).join('');

            if (ordersData.length === 0) {{
                 container.innerHTML = '<p class="text-center p-8 text-gray-500 bg-white rounded-xl shadow-md">No orders received yet.</p>';
            }}
        }}

        function renderFeedbackAdmin() {{
            const container = document.getElementById('admin-feedback-list');
            container.innerHTML = feedbackData.sort((a, b) => b.createdAt - a.createdAt).map(feedback => {{
                const date = new Date(feedback.createdAt).toLocaleString();
                return `
                    <div class="bg-white p-4 rounded-xl shadow-md mb-3 border-l-4 border-blue-600">
                        <p class="text-sm font-semibold text-gray-700 mb-1">From: ${{feedback.customerName}}</p>
                        <p class="text-xs text-gray-500 mb-2">Date: ${{date}}</p>
                        <p class="text-gray-800 whitespace-pre-wrap">${{feedback.message}}</p>
                    </div>
                `;
            }}).join('');

            if (feedbackData.length === 0) {{
                 container.innerHTML = '<p class="text-center p-8 text-gray-500 bg-white rounded-xl shadow-md">No feedback received yet.</p>';
            }}
        }}

        window.updateOrderStatus = async (orderId, newStatus) => {{
            if (!isFirebaseInitialized) {{ showMessage('Database not available.', 'error'); return; }}
            if (!isAuthReady) {{ showMessage('Authentication not ready.', 'error'); return; }}

            const ownerReplyElement = document.getElementById(`reply-${{orderId}}`);
            const ownerReply = ownerReplyElement.value;
            
            const ordersRef = getPublicCollectionRef('orders');
            if (!ordersRef) {{ return; }}
            const orderRef = doc(ordersRef, orderId);

            let finalReply = ownerReply;
            const currentOrder = ordersData.find(o => o.id === orderId);

            // Logic to insert payment details ONLY if confirming and the default/initial message is detected.
            if (newStatus === 'Confirmed' && currentOrder && 
                (currentOrder.ownerReply.includes('received!') || !ownerReply)) {{
                
                finalReply = `Your order has been confirmed! Please make a transfer of ${{formatNaira(currentOrder.total)}} to the following account to proceed:

**Bank:** ${{ACCOUNT_DETAILS.bank}}
**Account Name:** ${{ACCOUNT_DETAILS.account_name}}
**Account Number:** ${{ACCOUNT_DETAILS.account_number}}

**IMPORTANT:** Reply to this message thread (or contact us) with proof of payment. Once payment is verified, we will mark the order as 'Completed' and dispatch your items. Thank you!`;
            }} else if (newStatus !== 'Confirmed' && !finalReply) {{
                // Prevent empty reply on status change if nothing was typed
                 finalReply = currentOrder?.ownerReply || 'Order status updated.';
            }}

            try {{
                await updateDoc(orderRef, {{
                    status: newStatus,
                    ownerReply: finalReply,
                }});
                // Update the textarea immediately with the generated reply for visual confirmation in admin view
                ownerReplyElement.value = finalReply; 
                showMessage(`Order ${{orderId.substring(0, 8)}}... updated to ${{newStatus}}!`, 'success');
            }} catch (e) {{
                console.error("Error updating document: ", e);
                showMessage('Error updating order status.', 'error');
            }}
        }};

    </script>
</head>
<body>

    <div id="notification-box" class="fixed top-0 inset-x-0 z-50 p-4 max-w-sm mx-auto"></div>

    <div class="min-h-screen bg-gray-50">
        <nav class="bg-gray-800">
            <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                <div class="flex items-center justify-between h-16">
                    <div class="flex items-center">
                        <div class="flex-shrink-0 text-2xl font-extrabold text-yellow-500">
                            Yara's Bite Kitchen
                        </div>
                        <div class="hidden md:block">
                            <div class="ml-10 flex items-baseline space-x-4">
                                <a href="#" data-page="menu" class="nav-link bg-yellow-600 text-white px-3 py-2 rounded-md text-sm font-medium transition duration-150">Order Menu</a>
                                <a href="#" data-page="status" class="nav-link text-gray-300 hover:bg-yellow-500 hover:text-white px-3 py-2 rounded-md text-sm font-medium transition duration-150">Order Status</a>
                                <a href="#" data-page="feedback" class="nav-link text-gray-300 hover:bg-yellow-500 hover:text-white px-3 py-2 rounded-md text-sm font-medium transition duration-150">Feedback</a>
                                <a href="#" data-page="admin" class="nav-link text-gray-300 hover:bg-yellow-500 hover:text-white px-3 py-2 rounded-md text-sm font-medium transition duration-150 relative">
                                    Admin Panel
                                    <span id="admin-notification-badge" class="hidden absolute top-0 right-0 inline-flex items-center justify-center px-2 py-1 text-xs font-bold leading-none text-red-100 transform translate-x-1/2 -translate-y-1/2 bg-red-600 rounded-full"></span>
                                </a>
                            </div>
                        </div>
                    </div>
                    <div class="text-sm text-gray-400 font-mono" id="userIdDisplay"></div>
                </div>
            </div>
        </nav>

        <div id="app-container" class="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">

            <!-- Order Menu Page -->
            <div id="menu-container" class="page-container p-6 bg-white shadow-2xl rounded-xl">
                <h1 class="text-3xl font-extrabold text-gray-900 mb-6 border-b pb-2">Yara's Bite KItchen Menu & Ordering</h1>
                
                <div class="grid grid-cols-1 lg:grid-cols-3 gap-8">
                    <!-- Menu List (Left/Center) -->
                    <div class="lg:col-span-2">
                        <div id="menu-list" class="space-y-4">
                            <!-- Menu items rendered here -->
                        </div>
                    </div>
                    
                    <!-- Order Summary (Right) -->
                    <div class="lg:col-span-1 bg-gray-100 p-4 rounded-xl shadow-inner sticky top-6 self-start">
                        <h2 class="text-xl font-bold text-gray-800 mb-4 border-b pb-2">Your Current Order</h2>
                        
                        <div class="responsive-table">
                            <table class="w-full text-sm text-gray-600">
                                <thead>
                                    <tr class="bg-gray-200 text-gray-700 rounded-t-lg">
                                        <th class="p-3 text-left">Item</th>
                                        <th class="p-3 text-right">Price</th>
                                        <th class="p-3 text-center">Qty</th>
                                        <th class="p-3 text-right">Subtotal</th>
                                    </tr>
                                </thead>
                                <tbody id="order-summary-body" class="bg-white rounded-b-lg">
                                    <!-- Order items will be injected here -->
                                </tbody>
                            </table>
                        </div>

                        <div class="mt-4 pt-4 border-t border-gray-300 flex justify-between items-center">
                            <p class="text-lg font-bold text-gray-800">TOTAL:</p>
                            <p id="order-total" class="text-2xl font-extrabold text-red-600">₦0</p>
                        </div>
                        
                        <form id="submit-order-form" class="mt-6 space-y-3">
                            <input type="text" id="customer-name" placeholder="Your Name" required class="w-full p-3 border border-gray-300 rounded-lg focus:ring-yellow-500 focus:border-yellow-500 shadow-sm">
                            <input type="tel" id="customer-phone" placeholder="Phone Number" required class="w-full p-3 border border-gray-300 rounded-lg focus:ring-yellow-500 focus:border-yellow-500 shadow-sm">
                            <textarea id="customer-address" placeholder="Delivery Address" rows="2" required class="w-full p-3 border border-gray-300 rounded-lg focus:ring-yellow-500 focus:border-yellow-500 shadow-sm"></textarea>
                            <button type="submit" id="submit-order-btn" disabled class="w-full bg-yellow-500 hover:bg-yellow-600 text-white font-extrabold py-3 rounded-xl shadow-lg transition duration-150 transform hover:scale-[1.01] focus:outline-none focus:ring-4 focus:ring-yellow-300">
                                Place Order & Proceed to Payment
                            </button>
                        </form>
                    </div>
                </div>
            </div>

            <!-- Order Status Page -->
            <div id="status-container" class="page-container p-6 bg-white shadow-2xl rounded-xl hidden">
                <h1 class="text-3xl font-extrabold text-gray-900 mb-6 border-b pb-2">Check Your Order Status</h1>
                
                <form id="check-status-form" class="mb-8 p-4 bg-gray-100 rounded-xl shadow-inner flex space-x-3">
                    <input type="text" id="status-id-input" placeholder="Enter Your Order ID" required class="flex-grow p-3 border border-gray-300 rounded-lg focus:ring-blue-500 focus:border-blue-500 shadow-sm">
                    <button type="submit" class="bg-blue-600 hover:bg-blue-700 text-white font-bold py-3 px-6 rounded-xl shadow-md transition duration-150">Check Status</button>
                </form>

                <div id="status-details" class="bg-white p-6 rounded-xl shadow-lg border border-gray-200">
                    <p class="text-center text-gray-500">Enter an Order ID above or place a new order to see real-time updates here.</p>
                </div>
            </div>

            <!-- Feedback Page -->
            <div id="feedback-container" class="page-container p-6 bg-white shadow-2xl rounded-xl hidden">
                <h1 class="text-3xl font-extrabold text-gray-900 mb-6 border-b pb-2">Share Your Feedback</h1>
                
                <form id="submit-feedback-form" class="space-y-4 max-w-lg mx-auto p-6 bg-yellow-50 rounded-xl shadow-lg border border-yellow-200">
                    <p class="text-gray-700 text-sm">We value your opinion! Let us know about your experience.</p>
                    <input type="text" id="feedback-name" placeholder="Your Name (Optional)" class="w-full p-3 border border-gray-300 rounded-lg focus:ring-yellow-500 focus:border-yellow-500 shadow-sm">
                    <textarea id="feedback-message" placeholder="Your feedback or suggestion here..." rows="6" required class="w-full p-3 border border-gray-300 rounded-lg focus:ring-yellow-500 focus:border-yellow-500 shadow-sm"></textarea>
                    <button type="submit" class="w-full bg-yellow-500 hover:bg-yellow-600 text-white font-bold py-3 rounded-lg shadow-md transition duration-150">Submit Feedback</button>
                </form>
            </div>

            <!-- Admin Panel Page -->
            <div id="admin-container" class="page-container p-6 bg-white shadow-2xl rounded-xl hidden">
                <h1 class="text-3xl font-extrabold text-gray-900 mb-6 border-b pb-2">Admin Panel (Owner View)</h1>
                
                <div class="grid grid-cols-1 lg:grid-cols-2 gap-8">
                    <!-- Orders List -->
                    <div>
                        <h2 class="text-2xl font-bold text-gray-800 mb-4 flex items-center">
                            Recent Orders
                            <span class="ml-2 text-sm text-yellow-600"> (Live Updates)</span>
                        </h2>
                        <div id="admin-orders-list" class="space-y-4">
                            <p class="text-center p-8 text-gray-500 bg-gray-100 rounded-xl">Loading orders...</p>
                        </div>
                    </div>

                    <!-- Feedback List -->
                    <div>
                        <h2 class="text-2xl font-bold text-gray-800 mb-4">Customer Feedback</h2>
                        <div id="admin-feedback-list" class="space-y-4">
                            <p class="text-center p-8 text-gray-500 bg-gray-100 rounded-xl">Loading feedback...</p>
                        </div>
                    </div>
                </div>
            </div>

        </div>
    </div>

</body>
</html>
"""

@app.route("/")
def index():
    """Renders the single-file HTML application."""
    menu_json = json.dumps(MENU_ITEMS)
    account_json = json.dumps(ACCOUNT_DETAILS)
    html_content = get_html_content(menu_json, account_json)
    return render_template_string(html_content)

if __name__ == "__main__":
    # Use environment variable PORT if available for deployment, otherwise default to 5000
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)