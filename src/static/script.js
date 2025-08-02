// Global state
let currentUser = null;
let currentPage = 'home';
let equipment = [];
let memberSchedule = [];
let reservedEquipment = [];
let workoutStreak = 0;
let attendanceHistory = [];

// DOM elements
const pages = document.querySelectorAll('.page');
const navLinks = document.querySelectorAll('.nav-link');
const loginBtn = document.getElementById('login-btn');
const registerBtn = document.getElementById('register-btn');
const logoutBtn = document.getElementById('logout-btn');
const userMenu = document.getElementById('user-menu');
const userName = document.getElementById('user-name');
const loadingSpinner = document.getElementById('loading-spinner');

// Initialize app
document.addEventListener('DOMContentLoaded', function() {
    initializeEventListeners();
    checkAuthStatus();
    loadClasses();
    initializeEquipment();
    initializeAttendanceSystem();
});

// Event Listeners
function initializeEventListeners() {
    // Navigation
    navLinks.forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const page = link.getAttribute('data-page');
            navigateToPage(page);
        });
    });

    // Auth buttons
    loginBtn.addEventListener('click', () => openModal('login-modal'));
    registerBtn.addEventListener('click', () => openModal('register-modal'));
    logoutBtn.addEventListener('click', logout);

    // Hero buttons
    document.getElementById('hero-join-btn').addEventListener('click', () => {
        if (currentUser) {
            navigateToPage('membership');
        } else {
            openModal('register-modal');
        }
    });

    document.getElementById('hero-classes-btn').addEventListener('click', () => {
        navigateToPage('classes');
    });

    // Forms
    document.getElementById('login-form').addEventListener('submit', handleLogin);
    document.getElementById('register-form').addEventListener('submit', handleRegister);
    document.getElementById('payment-form').addEventListener('submit', handlePayment);

    // Modal close buttons
    document.querySelectorAll('.modal-close').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const modalId = btn.getAttribute('data-modal');
            closeModal(modalId);
        });
    });

    // Close modals on backdrop click
    document.querySelectorAll('.modal').forEach(modal => {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                modal.classList.remove('active');
            }
        });
    });

    // Class filters
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            const filter = btn.getAttribute('data-filter');
            filterClasses(filter);
        });
    });

    // Membership plan buttons
    document.querySelectorAll('[data-plan]').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const plan = btn.getAttribute('data-plan');
            selectMembershipPlan(plan);
        });
    });

    // Equipment category buttons
    document.querySelectorAll('.category-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            document.querySelectorAll('.category-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            const category = btn.getAttribute('data-category');
            filterEquipment(category);
        });
    });

    // Schedule filter buttons
    document.querySelectorAll('[data-filter]').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const filter = btn.getAttribute('data-filter');
            filterSchedule(filter);
        });
    });

    // Mobile app feature buttons
    document.getElementById('qr-checkin-btn')?.addEventListener('click', handleQRCheckin);
    document.getElementById('progress-btn')?.addEventListener('click', showProgressModal);
    document.getElementById('notifications-btn')?.addEventListener('click', showNotificationsModal);
    document.getElementById('social-btn')?.addEventListener('click', showSocialModal);

    // Attendance system buttons
    document.getElementById('mark-attendance-btn')?.addEventListener('click', markAttendance);
    document.getElementById('view-streak-btn')?.addEventListener('click', showStreakHistory);
    document.getElementById('reset-streak-btn')?.addEventListener('click', resetStreak);

    // Mobile navigation toggle
    const navToggle = document.getElementById('nav-toggle');
    const navMenu = document.getElementById('nav-menu');
    
    navToggle.addEventListener('click', () => {
        navMenu.classList.toggle('active');
    });
}

// Attendance System
function initializeAttendanceSystem() {
    // Load attendance data from localStorage (in real app, this would come from backend)
    const savedAttendance = localStorage.getItem('attendanceHistory');
    if (savedAttendance) {
        attendanceHistory = JSON.parse(savedAttendance);
        calculateWorkoutStreak();
    }
}

function markAttendance() {
    if (!currentUser) {
        showToast('Please login to mark attendance', 'error');
        return;
    }

    const today = new Date().toISOString().split('T')[0];
    
    // Check if already marked attendance today
    const alreadyMarked = attendanceHistory.find(entry => entry.date === today);
    if (alreadyMarked) {
        showToast('Attendance already marked for today!', 'info');
        return;
    }

    // Add attendance for today
    attendanceHistory.push({
        date: today,
        timestamp: new Date().toISOString(),
        type: 'workout'
    });

    // Save to localStorage
    localStorage.setItem('attendanceHistory', JSON.stringify(attendanceHistory));
    
    // Recalculate streak
    calculateWorkoutStreak();
    
    showToast('Attendance marked successfully! Keep up the great work!', 'success');
    
    // Update UI if on dashboard
    if (currentPage === 'member-dashboard') {
        updateMemberStats();
    }
}

function calculateWorkoutStreak() {
    if (attendanceHistory.length === 0) {
        workoutStreak = 0;
        return;
    }

    // Sort attendance by date (newest first)
    const sortedAttendance = attendanceHistory
        .sort((a, b) => new Date(b.date) - new Date(a.date));

    let streak = 0;
    const today = new Date();
    const yesterday = new Date(today);
    yesterday.setDate(yesterday.getDate() - 1);

    // Check consecutive days
    for (let i = 0; i < sortedAttendance.length; i++) {
        const entryDate = new Date(sortedAttendance[i].date);
        const expectedDate = new Date(today);
        expectedDate.setDate(expectedDate.getDate() - i);

        if (entryDate.toDateString() === expectedDate.toDateString()) {
            streak++;
        } else {
            break;
        }
    }

    workoutStreak = streak;
}

function showStreakHistory() {
    if (!currentUser) {
        showToast('Please login to view streak history', 'error');
        return;
    }

    const modal = document.getElementById('streak-history-modal');
    const container = document.getElementById('streak-history-container');
    
    if (!container) return;

    container.innerHTML = '';
    
    if (attendanceHistory.length === 0) {
        container.innerHTML = '<p class="no-data">No attendance records found.</p>';
    } else {
        // Group by month
        const groupedByMonth = {};
        attendanceHistory.forEach(entry => {
            const month = new Date(entry.date).toLocaleDateString('en-US', { 
                year: 'numeric', 
                month: 'long' 
            });
            if (!groupedByMonth[month]) {
                groupedByMonth[month] = [];
            }
            groupedByMonth[month].push(entry);
        });

        Object.keys(groupedByMonth).forEach(month => {
            const monthDiv = document.createElement('div');
            monthDiv.className = 'streak-month';
            monthDiv.innerHTML = `<h3>${month}</h3>`;
            
            const daysDiv = document.createElement('div');
            daysDiv.className = 'streak-days';
            
            groupedByMonth[month].forEach(entry => {
                const dayDiv = document.createElement('div');
                dayDiv.className = 'streak-day';
                dayDiv.innerHTML = `
                    <span class="date">${new Date(entry.date).getDate()}</span>
                    <span class="type">${entry.type}</span>
                `;
                daysDiv.appendChild(dayDiv);
            });
            
            monthDiv.appendChild(daysDiv);
            container.appendChild(monthDiv);
        });
    }

    openModal('streak-history-modal');
}

function resetStreak() {
    if (!currentUser) {
        showToast('Please login to reset streak', 'error');
        return;
    }

    if (confirm('Are you sure you want to reset your workout streak? This action cannot be undone.')) {
        attendanceHistory = [];
        workoutStreak = 0;
        localStorage.setItem('attendanceHistory', JSON.stringify(attendanceHistory));
        
        showToast('Workout streak reset successfully', 'success');
        
        // Update UI if on dashboard
        if (currentPage === 'member-dashboard') {
            updateMemberStats();
        }
    }
}

function updateMemberStats() {
    // Update workout streak display
    const streakElement = document.getElementById('workout-streak');
    if (streakElement) {
        streakElement.textContent = workoutStreak;
    }
}

// Navigation
function navigateToPage(page) {
    // Hide all pages
    pages.forEach(p => p.classList.remove('active'));
    
    // Show selected page
    const targetPage = document.getElementById(`${page}-page`);
    if (targetPage) {
        targetPage.classList.add('active');
        currentPage = page;
        
        // Update navigation
        navLinks.forEach(link => {
            link.classList.remove('active');
            if (link.getAttribute('data-page') === page) {
                link.classList.add('active');
            }
        });

        // Load page-specific data
        if (page === 'dashboard' && currentUser && currentUser.role === 'admin') {
            loadDashboardData();
        } else if (page === 'classes') {
            loadClasses();
        } else if (page === 'equipment') {
            loadEquipment();
        } else if (page === 'member-dashboard') {
            loadMemberDashboard();
        } else if (page === 'mobile-features') {
            showQRCode();
        }
    }
}

// Equipment Management
function initializeEquipment() {
    equipment = [
        {
            id: 1,
            name: 'Treadmill Pro X1',
            category: 'cardio',
            status: 'available',
            location: 'Cardio Zone A',
            description: 'High-end treadmill with incline and heart rate monitoring',
            image: 'https://via.placeholder.com/300x200?text=Treadmill'
        },
        {
            id: 2,
            name: 'Smith Machine',
            category: 'strength',
            status: 'available',
            location: 'Strength Zone B',
            description: 'Versatile strength training machine for compound movements',
            image: 'https://via.placeholder.com/300x200?text=Smith+Machine'
        },
        {
            id: 3,
            name: 'Rowing Machine',
            category: 'cardio',
            status: 'in-use',
            location: 'Cardio Zone B',
            description: 'Full-body cardio workout with resistance adjustment',
            image: 'https://via.placeholder.com/300x200?text=Rowing+Machine'
        },
        {
            id: 4,
            name: 'Cable Crossover',
            category: 'strength',
            status: 'available',
            location: 'Strength Zone A',
            description: 'Multi-functional cable machine for various exercises',
            image: 'https://via.placeholder.com/300x200?text=Cable+Machine'
        },
        {
            id: 5,
            name: 'Yoga Studio',
            category: 'flexibility',
            status: 'available',
            location: 'Mind & Body Zone',
            description: 'Dedicated space with mats, blocks, and meditation area',
            image: 'https://via.placeholder.com/300x200?text=Yoga+Studio'
        },
        {
            id: 6,
            name: 'Functional Training Area',
            category: 'functional',
            status: 'available',
            location: 'Functional Zone',
            description: 'Open space with TRX, kettlebells, and resistance bands',
            image: 'https://via.placeholder.com/300x200?text=Functional+Area'
        }
    ];
}

function loadEquipment() {
    displayEquipment(equipment);
}

function displayEquipment(equipmentList) {
    const equipmentGrid = document.getElementById('equipment-grid');
    equipmentGrid.innerHTML = '';

    equipmentList.forEach(item => {
        const equipmentCard = createEquipmentCard(item);
        equipmentGrid.appendChild(equipmentCard);
    });
}

function createEquipmentCard(item) {
    const card = document.createElement('div');
    card.className = 'equipment-card';
    
    card.innerHTML = `
        <div class="equipment-image">
            <img src="${item.image}" alt="${item.name}">
            <div class="equipment-status ${item.status}">${item.status}</div>
        </div>
        <div class="equipment-content">
            <h3>${item.name}</h3>
            <p class="equipment-location"><i class="fas fa-map-marker-alt"></i> ${item.location}</p>
            <p class="equipment-description">${item.description}</p>
            <div class="equipment-actions">
                <button class="btn btn-primary" onclick="reserveEquipment(${item.id})" 
                        ${item.status === 'in-use' ? 'disabled' : ''}>
                    ${item.status === 'in-use' ? 'In Use' : 'Reserve'}
                </button>
            </div>
        </div>
    `;

    return card;
}

function filterEquipment(category) {
    const filteredEquipment = category === 'all' 
        ? equipment 
        : equipment.filter(item => item.category === category);
    displayEquipment(filteredEquipment);
}

function reserveEquipment(equipmentId) {
    if (!currentUser) {
        openModal('login-modal');
        return;
    }
    
    const eq = equipment.find(e => e.id === equipmentId);
    if (eq && eq.status === 'available') {
        eq.status = 'reserved';
        reservedEquipment.push(eq);
        showToast('Equipment reserved successfully!', 'success');
        loadEquipment();
        // If on dashboard, refresh reserved equipment list
        if (currentPage === 'member-dashboard') {
            showReservedEquipment();
        }
    }
}

function showReservedEquipment() {
    const container = document.getElementById('equipment-usage');
    if (!container) return;
    container.innerHTML = '';
    if (reservedEquipment.length === 0) {
        container.innerHTML = '<p class="no-data">No reserved equipment.</p>';
        return;
    }
    reservedEquipment.forEach(eq => {
        const div = document.createElement('div');
        div.className = 'equipment-card';
        div.innerHTML = `
            <div class="equipment-image">
                <img src="${eq.image}" alt="${eq.name}">
                <div class="equipment-status reserved">Reserved</div>
            </div>
            <div class="equipment-content">
                <h3>${eq.name}</h3>
                <p class="equipment-location"><i class="fas fa-map-marker-alt"></i> ${eq.location}</p>
                <p class="equipment-description">${eq.description}</p>
            </div>
        `;
        container.appendChild(div);
    });
}

// Member Dashboard
async function loadMemberDashboard() {
    if (!currentUser) return;
    try {
        const response = await fetch('/api/members/my-profile', {
            credentials: 'include'
        });
        let memberData = null;
        if (response.ok) {
            memberData = await response.json();
            updateMemberStats(memberData);
        }
        loadMemberSchedule();
        showReservedEquipment();
        updateMemberStats(); // Update streak display
    } catch (error) {
        console.error('Error loading member dashboard:', error);
        showToast('Failed to load dashboard data', 'error');
    }
}

function updateMemberStats(memberData) {
    if (memberData) {
        const member = memberData;
        // Calculate days remaining from today to membership_end
        const membershipEnd = new Date(member.membership_end);
        const today = new Date();
        const daysRemaining = Math.max(0, Math.ceil((membershipEnd - today) / (1000 * 60 * 60 * 24)));
        document.getElementById('membership-days').textContent = daysRemaining;
    }
    
    // Update workout streak
    const streakElement = document.getElementById('workout-streak');
    if (streakElement) {
        streakElement.textContent = workoutStreak;
    }
}

async function loadMemberSchedule() {
    try {
        const response = await fetch('/api/bookings/my-bookings', {
            credentials: 'include'
        });
        if (response.ok) {
            const bookings = await response.json();
            displayMemberSchedule(bookings);
        }
    } catch (error) {
        console.error('Error loading member schedule:', error);
    }
}

function displayMemberSchedule(bookings) {
    const scheduleList = document.getElementById('my-schedule-list');
    scheduleList.innerHTML = '';
    if (!bookings || bookings.length === 0) {
        scheduleList.innerHTML = '<p class="no-data">No bookings found.</p>';
        return;
    }
    bookings.forEach(booking => {
        const scheduleItem = createScheduleItem(booking);
        scheduleList.appendChild(scheduleItem);
    });
}

function createScheduleItem(booking) {
    const item = document.createElement('div');
    item.className = 'schedule-item';
    // Use backend fields: class_name, class_date, class_time, status
    const classDate = booking.class_date ? new Date(booking.class_date) : null;
    const isPast = classDate && classDate < new Date();
    item.innerHTML = `
        <div class="schedule-info">
            <h4>${booking.class_name || ''}</h4>
            <p><i class="fas fa-calendar"></i> ${classDate ? classDate.toLocaleDateString() : ''}</p>
            <p><i class="fas fa-clock"></i> ${booking.class_time || ''}</p>
        </div>
        <div class="schedule-status">
            <span class="status-badge ${booking.status}">${booking.status}</span>
            ${!isPast ? `<button class="btn btn-sm btn-outline" onclick="cancelBooking(${booking.id})">Cancel</button>` : ''}
        </div>
    `;
    return item;
}

function filterSchedule(filter) {
    const scheduleItems = document.querySelectorAll('.schedule-item');
    const today = new Date();
    
    scheduleItems.forEach(item => {
        const dateText = item.querySelector('p').textContent;
        const classDate = new Date(dateText.split(' ')[1]); // Extract date from text
        
        let show = false;
        switch (filter) {
            case 'upcoming':
                show = classDate >= today;
                break;
            case 'past':
                show = classDate < today;
                break;
            case 'all':
                show = true;
                break;
        }
        
        item.style.display = show ? 'block' : 'none';
    });
}

async function cancelBooking(bookingId) {
    if (!confirm('Are you sure you want to cancel this booking?')) return;
    
    try {
        const response = await fetch(`/api/bookings/${bookingId}`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
            },
            credentials: 'include',
            body: JSON.stringify({ status: 'cancelled' })
        });

        if (response.ok) {
            showToast('Booking cancelled successfully', 'success');
            loadMemberSchedule();
        } else {
            showToast('Failed to cancel booking', 'error');
        }
    } catch (error) {
        console.error('Error cancelling booking:', error);
        showToast('Failed to cancel booking', 'error');
    }
}

// Mobile App Features
function handleQRCheckin() {
    if (!currentUser) {
        openModal('login-modal');
        return;
    }
    
    // Simulate QR code check-in
    showToast('QR Code check-in successful! Welcome to FitFlow!', 'success');
}

function showProgressModal() {
    if (!currentUser) {
        openModal('login-modal');
        return;
    }
    
    showToast('Progress tracking feature coming soon!', 'info');
}

function showNotificationsModal() {
    if (!currentUser) {
        openModal('login-modal');
        return;
    }
    
    showToast('Notification settings feature coming soon!', 'info');
}

function showSocialModal() {
    if (!currentUser) {
        openModal('login-modal');
        return;
    }
    
    showToast('Social features coming soon!', 'info');
}

// Authentication
async function checkAuthStatus() {
    try {
        const response = await fetch('/api/auth/check-session', {
            credentials: 'include'
        });
        const data = await response.json();
        
        if (data.authenticated) {
            currentUser = data.user;
            updateUIForLoggedInUser();
        } else {
            updateUIForLoggedOutUser();
        }
    } catch (error) {
        console.error('Auth check failed:', error);
        updateUIForLoggedOutUser();
    }
}

async function handleLogin(e) {
    e.preventDefault();
    showLoading();
    
    const formData = new FormData(e.target);
    const loginData = {
        username: formData.get('username'),
        password: formData.get('password')
    };

    try {
        const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            credentials: 'include',
            body: JSON.stringify(loginData)
        });

        const data = await response.json();
        
        if (response.ok) {
            currentUser = data.user;
            updateUIForLoggedInUser();
            closeModal('login-modal');
            showToast('Login successful!', 'success');
            e.target.reset();
        } else {
            showToast(data.error || 'Login failed', 'error');
        }
    } catch (error) {
        console.error('Login error:', error);
        showToast('Login failed. Please try again.', 'error');
    } finally {
        hideLoading();
    }
}

async function handleRegister(e) {
    e.preventDefault();
    showLoading();
    
    const formData = new FormData(e.target);
    const registerData = {
        username: formData.get('username'),
        email: formData.get('email'),
        password: formData.get('password'),
        first_name: formData.get('first_name'),
        last_name: formData.get('last_name')
    };

    try {
        const response = await fetch('/api/auth/register', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(registerData)
        });

        const data = await response.json();
        
        if (response.ok) {
            showToast('Registration successful! Please login.', 'success');
            closeModal('register-modal');
            openModal('login-modal');
            e.target.reset();
        } else {
            showToast(data.error || 'Registration failed', 'error');
        }
    } catch (error) {
        console.error('Registration error:', error);
        showToast('Registration failed. Please try again.', 'error');
    } finally {
        hideLoading();
    }
}

async function logout() {
    showLoading();
    
    try {
        const response = await fetch('/api/auth/logout', {
            method: 'POST',
            credentials: 'include'
        });

        if (response.ok) {
            currentUser = null;
            updateUIForLoggedOutUser();
            navigateToPage('home');
            showToast('Logged out successfully', 'success');
        }
    } catch (error) {
        console.error('Logout error:', error);
        showToast('Logout failed', 'error');
    } finally {
        hideLoading();
    }
}

function updateUIForLoggedInUser() {
    loginBtn.style.display = 'none';
    registerBtn.style.display = 'none';
    userMenu.style.display = 'flex';
    userName.textContent = `${currentUser.first_name} ${currentUser.last_name}`;
    
    // Show role-based elements
    if (currentUser.role === 'admin') {
        document.querySelectorAll('.admin-only').forEach(el => {
            el.style.display = 'block';
        });
    }
    
    if (currentUser.role === 'member') {
        document.querySelectorAll('.member-only').forEach(el => {
            el.style.display = 'block';
        });
    }
}

function updateUIForLoggedOutUser() {
    loginBtn.style.display = 'inline-flex';
    registerBtn.style.display = 'inline-flex';
    userMenu.style.display = 'none';
    
    // Hide role-based elements
    document.querySelectorAll('.admin-only, .member-only').forEach(el => {
        el.style.display = 'none';
    });
}

// Classes
async function loadClasses() {
    try {
        const response = await fetch('/api/classes/');
        const classes = await response.json();
        
        if (response.ok) {
            displayClasses(classes);
        } else {
            showToast('Failed to load classes', 'error');
        }
    } catch (error) {
        console.error('Error loading classes:', error);
        showToast('Failed to load classes', 'error');
    }
}

function displayClasses(classes) {
    const classesGrid = document.getElementById('classes-grid');
    classesGrid.innerHTML = '';

    if (classes.length === 0) {
        classesGrid.innerHTML = '<p class="no-data">No classes available at the moment.</p>';
        return;
    }

    classes.forEach(classItem => {
        const classCard = createClassCard(classItem);
        classesGrid.appendChild(classCard);
    });
}

function createClassCard(classItem) {
    const card = document.createElement('div');
    card.className = 'class-card';
    card.setAttribute('data-date', classItem.date);
    
    const classDate = new Date(classItem.date);
    const today = new Date();
    const tomorrow = new Date(today);
    tomorrow.setDate(tomorrow.getDate() + 1);
    
    let dateLabel = classDate.toLocaleDateString();
    if (classDate.toDateString() === today.toDateString()) {
        dateLabel = 'Today';
    } else if (classDate.toDateString() === tomorrow.toDateString()) {
        dateLabel = 'Tomorrow';
    }

    card.innerHTML = `
        <div class="class-header">
            <h3 class="class-title">${classItem.class_name}</h3>
            <p class="class-instructor">with ${classItem.instructor_name || 'Instructor'}</p>
        </div>
        <div class="class-body">
            <div class="class-info">
                <span><i class="fas fa-calendar"></i> ${dateLabel}</span>
                <span><i class="fas fa-clock"></i> ${classItem.start_time} - ${classItem.end_time}</span>
            </div>
            <p class="class-description">${classItem.description || 'Join us for an amazing fitness experience!'}</p>
            <div class="class-footer">
                <span class="class-spots">${classItem.available_spots} spots available</span>
                <button class="btn btn-primary" onclick="bookClass(${classItem.id})" 
                        ${!currentUser || classItem.available_spots <= 0 ? 'disabled' : ''}>
                    ${!currentUser ? 'Login to Book' : classItem.available_spots <= 0 ? 'Full' : 'Book Now'}
                </button>
            </div>
        </div>
    `;

    return card;
}

function filterClasses(filter) {
    const classCards = document.querySelectorAll('.class-card');
    const today = new Date().toISOString().split('T')[0];
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 1);
    const tomorrowStr = tomorrow.toISOString().split('T')[0];

    classCards.forEach(card => {
        const cardDate = card.getAttribute('data-date');
        let show = false;

        switch (filter) {
            case 'all':
                show = true;
                break;
            case 'today':
                show = cardDate === today;
                break;
            case 'tomorrow':
                show = cardDate === tomorrowStr;
                break;
        }

        card.style.display = show ? 'block' : 'none';
    });
}

async function bookClass(classId) {
    if (!currentUser) {
        openModal('login-modal');
        return;
    }

    showLoading();

    try {
        const response = await fetch('/api/bookings/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            credentials: 'include',
            body: JSON.stringify({ class_id: classId })
        });

        const data = await response.json();

        if (response.ok) {
            showToast('Class booked successfully!', 'success');
            loadClasses(); // Refresh classes to update available spots
        } else {
            showToast(data.error || 'Booking failed', 'error');
        }
    } catch (error) {
        console.error('Booking error:', error);
        showToast('Booking failed. Please try again.', 'error');
    } finally {
        hideLoading();
    }
}

// Membership
function selectMembershipPlan(plan) {
    if (!currentUser) {
        openModal('login-modal');
        return;
    }

    const plans = {
        basic: { name: 'Basic', price: 29.99 },
        premium: { name: 'Premium', price: 49.99 },
        vip: { name: 'VIP', price: 79.99 }
    };

    const selectedPlan = plans[plan];
    if (selectedPlan) {
        showPaymentModal('membership', selectedPlan, { membership_type: plan });
    }
}

function showPaymentModal(type, item, metadata = {}) {
    const modal = document.getElementById('payment-modal');
    const summary = document.getElementById('payment-summary');
    
    summary.innerHTML = `
        <div class="payment-item">
            <h3>${item.name}</h3>
            <p class="payment-price">$${item.price}</p>
        </div>
    `;

    // Store payment data for form submission
    modal.setAttribute('data-type', type);
    modal.setAttribute('data-item', JSON.stringify(item));
    modal.setAttribute('data-metadata', JSON.stringify(metadata));

    openModal('payment-modal');
}

async function handlePayment(e) {
    e.preventDefault();
    showLoading();

    const modal = document.getElementById('payment-modal');
    const type = modal.getAttribute('data-type');
    const item = JSON.parse(modal.getAttribute('data-item'));
    const metadata = JSON.parse(modal.getAttribute('data-metadata'));

    const formData = new FormData(e.target);
    const password = formData.get('password');
    
    if (!password) {
        showToast('Password is required to confirm payment', 'error');
        hideLoading();
        return;
    }

    const paymentData = {
        payment_method: formData.get('payment_method'),
        password: password,
        ...metadata
    };

    try {
        let endpoint = '';
        if (type === 'membership') {
            endpoint = '/api/payments/process-membership';
        } else if (type === 'class') {
            endpoint = '/api/payments/process-class';
        }

        const response = await fetch(endpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            credentials: 'include',
            body: JSON.stringify(paymentData)
        });

        const data = await response.json();

        if (response.ok) {
            showToast('Payment processed successfully!', 'success');
            closeModal('payment-modal');
            e.target.reset();
        } else {
            showToast(data.error || 'Payment failed', 'error');
        }
    } catch (error) {
        console.error('Payment error:', error);
        showToast('Payment failed. Please try again.', 'error');
    } finally {
        hideLoading();
    }
}

// Dashboard
async function loadDashboardData() {
    if (!currentUser || currentUser.role !== 'admin') {
        return;
    }

    try {
        const response = await fetch('/api/dashboard/overview', {
            credentials: 'include'
        });
        const data = await response.json();

        if (response.ok) {
            updateDashboardStats(data);
            loadRecentMembers();
        } else {
            showToast('Failed to load dashboard data', 'error');
        }
    } catch (error) {
        console.error('Dashboard error:', error);
        showToast('Failed to load dashboard data', 'error');
    }
}

function updateDashboardStats(data) {
    document.getElementById('total-members').textContent = data.members.total;
    document.getElementById('total-classes').textContent = data.classes.total;
    document.getElementById('total-bookings').textContent = data.bookings.total;
    document.getElementById('total-revenue').textContent = `$${data.revenue.total.toFixed(2)}`;
}

async function loadRecentMembers() {
    try {
        const response = await fetch('/api/dashboard/members', {
            credentials: 'include'
        });
        const data = await response.json();

        if (response.ok) {
            displayRecentMembers(data.recent_members);
        }
    } catch (error) {
        console.error('Error loading recent members:', error);
    }
}

function displayRecentMembers(members) {
    const tbody = document.getElementById('recent-members');
    tbody.innerHTML = '';

    members.forEach(member => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${member.name}</td>
            <td><span class="badge badge-${member.membership_type}">${member.membership_type}</span></td>
            <td><span class="badge badge-${member.status}">${member.status}</span></td>
            <td>${new Date(member.created_at).toLocaleDateString()}</td>
        `;
        tbody.appendChild(row);
    });
}

// Utility Functions
function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
    }
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.remove('active');
        document.body.style.overflow = 'auto';
    }
}

function showLoading() {
    loadingSpinner.classList.add('active');
}

function hideLoading() {
    loadingSpinner.classList.remove('active');
}

function showToast(message, type = 'info') {
    const toastContainer = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;

    toastContainer.appendChild(toast);

    // Auto remove after 5 seconds
    setTimeout(() => {
        toast.style.animation = 'slideOut 0.3s ease forwards';
        setTimeout(() => {
            if (toast.parentNode) {
                toast.parentNode.removeChild(toast);
            }
        }, 300);
    }, 5000);
}

// Add slideOut animation
const style = document.createElement('style');
style.textContent = `
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
    
    .no-data {
        text-align: center;
        color: var(--text-light);
        font-size: 1.1rem;
        padding: 60px 20px;
        grid-column: 1 / -1;
    }
    
    .badge {
        padding: 4px 8px;
        border-radius: 12px;
        font-size: 0.8rem;
        font-weight: 500;
        text-transform: capitalize;
    }
    
    .badge-basic { background: #e3f2fd; color: #1976d2; }
    .badge-premium { background: #f3e5f5; color: #7b1fa2; }
    .badge-vip { background: #fff3e0; color: #f57c00; }
    .badge-active { background: #e8f5e8; color: #2e7d32; }
    .badge-inactive { background: #ffebee; color: #c62828; }
    
    .member-only, .admin-only {
        display: none;
    }
    
    .equipment-card {
        background: white;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        overflow: hidden;
        transition: transform 0.2s;
    }
    
    .equipment-card:hover {
        transform: translateY(-2px);
    }
    
    .equipment-image {
        position: relative;
        height: 200px;
        overflow: hidden;
    }
    
    .equipment-image img {
        width: 100%;
        height: 100%;
        object-fit: cover;
    }
    
    .equipment-status {
        position: absolute;
        top: 10px;
        right: 10px;
        padding: 4px 8px;
        border-radius: 12px;
        font-size: 0.8rem;
        font-weight: 500;
    }
    
    .equipment-status.available {
        background: #e8f5e8;
        color: #2e7d32;
    }
    
    .equipment-status.in-use {
        background: #fff3e0;
        color: #f57c00;
    }
    
    .equipment-status.reserved {
        background: #e3f2fd;
        color: #1976d2;
    }
    
    .equipment-content {
        padding: 20px;
    }
    
    .equipment-location {
        color: var(--text-light);
        font-size: 0.9rem;
        margin: 8px 0;
    }
    
    .equipment-description {
        margin: 12px 0;
        line-height: 1.5;
    }
    
    .equipment-actions {
        display: flex;
        gap: 10px;
        margin-top: 15px;
    }
    
    .schedule-item {
        background: white;
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 15px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    
    .schedule-info h4 {
        margin: 0 0 8px 0;
        color: var(--text-dark);
    }
    
    .schedule-info p {
        margin: 5px 0;
        color: var(--text-light);
        font-size: 0.9rem;
    }
    
    .schedule-status {
        display: flex;
        flex-direction: column;
        align-items: flex-end;
        gap: 10px;
    }
    
    .status-badge {
        padding: 4px 8px;
        border-radius: 12px;
        font-size: 0.8rem;
        font-weight: 500;
    }
    
    .status-badge.confirmed {
        background: #e8f5e8;
        color: #2e7d32;
    }
    
    .status-badge.cancelled {
        background: #ffebee;
        color: #c62828;
    }
    
    .btn-sm {
        padding: 6px 12px;
        font-size: 0.8rem;
    }
    
    .mobile-features {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
        gap: 30px;
        margin-top: 40px;
    }
    
    .equipment-categories, .achievement-categories {
        display: flex;
        gap: 10px;
        margin-bottom: 30px;
        flex-wrap: wrap;
    }
    
    .category-btn, .achievement-category {
        padding: 8px 16px;
        border: 2px solid var(--primary-color);
        background: transparent;
        color: var(--primary-color);
        border-radius: 20px;
        cursor: pointer;
        transition: all 0.2s;
        font-weight: 500;
    }
    
    .category-btn.active, .achievement-category.active {
        background: var(--primary-color);
        color: white;
    }
    
    .equipment-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
        gap: 30px;
    }
    
    .member-stats {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 20px;
        margin-bottom: 40px;
    }
    
    .member-sections {
        display: grid;
        grid-template-columns: 1fr;
        gap: 30px;
    }
    
    .member-section {
        background: white;
        border-radius: 12px;
        padding: 30px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    }
    
    .schedule-filters {
        display: flex;
        gap: 10px;
        margin-bottom: 20px;
    }
    
    .streak-month {
        margin-bottom: 20px;
    }
    
    .streak-month h3 {
        margin: 0 0 10px 0;
        color: var(--text-dark);
        font-size: 1.2rem;
    }
    
    .streak-days {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(40px, 1fr));
        gap: 8px;
    }
    
    .streak-day {
        background: var(--primary-color);
        color: white;
        border-radius: 8px;
        padding: 8px;
        text-align: center;
        font-size: 0.8rem;
    }
    
    .streak-day .date {
        display: block;
        font-weight: bold;
    }
    
    .streak-day .type {
        display: block;
        font-size: 0.7rem;
        opacity: 0.8;
    }
`;
document.head.appendChild(style);

// Responsive/mobile improvements (basic)
window.addEventListener('resize', () => {
    document.body.classList.toggle('mobile', window.innerWidth < 600);
});
document.body.classList.toggle('mobile', window.innerWidth < 600);

