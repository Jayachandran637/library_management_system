// Main JavaScript file for Library Management System

// Initialize AOS (Animate on Scroll)
document.addEventListener('DOMContentLoaded', function() {
    AOS.init({
        duration: 1000,
        once: true,
        offset: 100,
        easing: 'ease-in-out'
    });

    // Initialize dark mode from session
    initializeDarkMode();

    // Initialize counters
    initializeCounters();

    // Initialize search functionality
    initializeSearch();

    // Initialize tooltips
    initializeTooltips();

    // Add loading spinner for AJAX requests
    initializeLoadingSpinner();

    // Initialize smooth scrolling
    initializeSmoothScroll();

    // Add floating animation to hero image
    addFloatingAnimation();
});

// Dark Mode Toggle
document.getElementById('darkModeToggle')?.addEventListener('click', function() {
    const body = document.body;
    const icon = this.querySelector('i');
    
    body.classList.toggle('dark-mode');
    
    if (body.classList.contains('dark-mode')) {
        icon.classList.remove('fa-moon');
        icon.classList.add('fa-sun');
        document.documentElement.setAttribute('data-bs-theme', 'dark');
        localStorage.setItem('darkMode', 'enabled');
    } else {
        icon.classList.remove('fa-sun');
        icon.classList.add('fa-moon');
        document.documentElement.setAttribute('data-bs-theme', 'light');
        localStorage.setItem('darkMode', 'disabled');
    }
    
    // Update AOS animations
    AOS.refresh();
});

function initializeDarkMode() {
    const darkModeToggle = document.getElementById('darkModeToggle');
    if (!darkModeToggle) return;
    
    const icon = darkModeToggle.querySelector('i');
    const darkModeEnabled = localStorage.getItem('darkMode') === 'enabled';
    
    if (darkModeEnabled) {
        document.body.classList.add('dark-mode');
        icon.classList.remove('fa-moon');
        icon.classList.add('fa-sun');
        document.documentElement.setAttribute('data-bs-theme', 'dark');
    }
}

// Animated Counters
function initializeCounters() {
    const counters = document.querySelectorAll('.counter');
    
    counters.forEach(counter => {
        const target = parseInt(counter.getAttribute('data-target'));
        const duration = 2000; // 2 seconds
        const step = target / (duration / 16); // 60fps
        
        let current = 0;
        
        const updateCounter = () => {
            current += step;
            if (current < target) {
                counter.textContent = Math.round(current);
                requestAnimationFrame(updateCounter);
            } else {
                counter.textContent = target;
            }
        };
        
        // Start animation when counter comes into view
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    updateCounter();
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.5 });
        
        observer.observe(counter);
    });
}

// Search Functionality
function initializeSearch() {
    const searchInput = document.getElementById('searchBooks');
    const searchResults = document.getElementById('searchResults');
    
    if (!searchInput) return;
    
    let debounceTimer;
    
    searchInput.addEventListener('input', function() {
        clearTimeout(debounceTimer);
        
        const query = this.value.trim();
        
        if (query.length < 2) {
            if (searchResults) {
                searchResults.style.display = 'none';
            }
            return;
        }
        
        debounceTimer = setTimeout(() => {
            performSearch(query);
        }, 300);
    });
}

function performSearch(query) {
    showLoadingSpinner();
    
    fetch(`/api/search-books?q=${encodeURIComponent(query)}`)
        .then(response => response.json())
        .then(books => {
            displaySearchResults(books);
            hideLoadingSpinner();
        })
        .catch(error => {
            console.error('Search error:', error);
            hideLoadingSpinner();
            showNotification('Search failed. Please try again.', 'error');
        });
}

function displaySearchResults(books) {
    const resultsContainer = document.getElementById('searchResults');
    if (!resultsContainer) return;
    
    if (books.length === 0) {
        resultsContainer.innerHTML = '<div class="text-center p-3">No books found</div>';
        resultsContainer.style.display = 'block';
        return;
    }
    
    let html = '<div class="list-group">';
    books.forEach(book => {
        html += `
            <a href="/book/${book.id}" class="list-group-item list-group-item-action">
                <div class="d-flex align-items-center">
                    <img src="/static/uploads/${book.cover}" alt="${book.title}" 
                         style="width: 50px; height: 50px; object-fit: cover; border-radius: 5px;">
                    <div class="ms-3">
                        <h6 class="mb-0">${book.title}</h6>
                        <small class="text-muted">${book.author}</small>
                        <span class="badge bg-success ms-2">Available: ${book.available}</span>
                    </div>
                </div>
            </a>
        `;
    });
    html += '</div>';
    
    resultsContainer.innerHTML = html;
    resultsContainer.style.display = 'block';
}

// Tooltips Initialization
function initializeTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

// Loading Spinner
function initializeLoadingSpinner() {
    // Show spinner on form submissions
    document.querySelectorAll('form').forEach(form => {
        form.addEventListener('submit', function() {
            if (!this.classList.contains('no-spinner')) {
                showLoadingSpinner();
            }
        });
    });
    
    // Show spinner on link clicks (except external links)
    document.querySelectorAll('a:not([target="_blank"])').forEach(link => {
        link.addEventListener('click', function(e) {
            if (!this.classList.contains('no-spinner') && !e.ctrlKey && !e.metaKey) {
                showLoadingSpinner();
            }
        });
    });
}

function showLoadingSpinner() {
    const spinner = document.getElementById('loadingSpinner');
    if (spinner) {
        spinner.style.display = 'block';
    }
}

function hideLoadingSpinner() {
    const spinner = document.getElementById('loadingSpinner');
    if (spinner) {
        spinner.style.display = 'none';
    }
}

// Smooth Scrolling
function initializeSmoothScroll() {
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            e.preventDefault();
            
            const targetId = this.getAttribute('href');
            if (targetId === '#') return;
            
            const target = document.querySelector(targetId);
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
}

// Floating Animation
function addFloatingAnimation() {
    const heroImage = document.querySelector('.hero-image img');
    if (heroImage) {
        heroImage.classList.add('animate-float');
    }
}

// Notification System
function showNotification(message, type = 'info') {
    Swal.fire({
        title: type.charAt(0).toUpperCase() + type.slice(1),
        text: message,
        icon: type,
        toast: true,
        position: 'top-end',
        showConfirmButton: false,
        timer: 3000,
        timerProgressBar: true,
        didOpen: (toast) => {
            toast.addEventListener('mouseenter', Swal.stopTimer);
            toast.addEventListener('mouseleave', Swal.resumeTimer);
        }
    });
}

// Form Validation
document.addEventListener('DOMContentLoaded', function() {
    const forms = document.querySelectorAll('.needs-validation');
    
    Array.from(forms).forEach(form => {
        form.addEventListener('submit', event => {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            
            form.classList.add('was-validated');
        }, false);
    });
});

// File Upload Preview
function previewImage(input, previewId) {
    if (input.files && input.files[0]) {
        const reader = new FileReader();
        
        reader.onload = function(e) {
            const preview = document.getElementById(previewId);
            if (preview) {
                preview.src = e.target.result;
                preview.style.display = 'block';
            }
        };
        
        reader.readAsDataURL(input.files[0]);
    }
}

// Infinite Scroll for Books
let currentPage = 1;
let loading = false;

window.addEventListener('scroll', function() {
    if (window.innerHeight + window.scrollY >= document.body.offsetHeight - 500) {
        if (!loading && document.getElementById('booksContainer')) {
            loadMoreBooks();
        }
    }
});

function loadMoreBooks() {
    loading = true;
    showLoadingSpinner();
    
    currentPage++;
    
    fetch(`/api/books?page=${currentPage}`)
        .then(response => response.json())
        .then(data => {
            appendBooks(data.books);
            loading = false;
            hideLoadingSpinner();
        })
        .catch(error => {
            console.error('Error loading more books:', error);
            loading = false;
            hideLoadingSpinner();
        });
}

function appendBooks(books) {
    const container = document.getElementById('booksContainer');
    if (!container) return;
    
    books.forEach(book => {
        const bookHtml = createBookCard(book);
        container.insertAdjacentHTML('beforeend', bookHtml);
    });
}

function createBookCard(book) {
    return `
        <div class="col-md-3 mb-4">
            <div class="card book-card h-100" data-aos="fade-up">
                <img src="/static/uploads/${book.cover}" class="card-img-top" alt="${book.title}">
                <div class="card-body">
                    <h5 class="card-title">${book.title}</h5>
                    <p class="card-text text-muted">${book.author}</p>
                    <div class="d-flex justify-content-between align-items-center">
                        <span class="badge bg-info">${book.category}</span>
                        <form method="POST" action="/borrow/${book.id}">
                            <button type="submit" class="btn btn-sm btn-primary" 
                                    ${!book.available ? 'disabled' : ''}>
                                <i class="fas fa-hand-holding-heart"></i> Borrow
                            </button>
                        </form>
                    </div>
                </div>
            </div>
        </div>
    `;
}

// Book Filtering
function filterBooks(category) {
    const url = new URL(window.location.href);
    url.searchParams.set('category', category);
    url.searchParams.set('page', '1');
    window.location.href = url.toString();
}

// Export data to CSV
function exportToCSV(data, filename) {
    const csv = data.map(row => 
        row.map(cell => 
            typeof cell === 'string' ? `"${cell.replace(/"/g, '""')}"` : cell
        ).join(',')
    ).join('\n');
    
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    
    a.href = url;
    a.download = filename;
    a.click();
    
    window.URL.revokeObjectURL(url);
}

// Chart.js initialization for admin dashboard
function initializeCharts(labels, data) {
    const ctx = document.getElementById('borrowChart')?.getContext('2d');
    if (!ctx) return;
    
    new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Books Borrowed',
                data: data,
                borderColor: '#0d6efd',
                backgroundColor: 'rgba(13, 110, 253, 0.1)',
                tension: 0.4,
                fill: true
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: {
                        display: false
                    }
                },
                x: {
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
}

// Confirmation dialogs
window.confirmDelete = function(event, itemName) {
    event.preventDefault();
    const form = event.target;
    
    Swal.fire({
        title: 'Are you sure?',
        text: `You are about to delete ${itemName}. This action cannot be undone.`,
        icon: 'warning',
        showCancelButton: true,
        confirmButtonColor: '#dc3545',
        cancelButtonColor: '#6c757d',
        confirmButtonText: 'Yes, delete it'
    }).then((result) => {
        if (result.isConfirmed) {
            form.submit();
        }
    });
    
    return false;
};

// Handle AJAX form submissions
document.addEventListener('submit', function(e) {
    if (e.target.classList.contains('ajax-form')) {
        e.preventDefault();
        
        const form = e.target;
        const formData = new FormData(form);
        
        showLoadingSpinner();
        
        fetch(form.action, {
            method: form.method,
            body: formData
        })
        .then(response => response.json())
        .then(data => {
            hideLoadingSpinner();
            
            if (data.success) {
                showNotification(data.message, 'success');
                if (data.redirect) {
                    setTimeout(() => {
                        window.location.href = data.redirect;
                    }, 1500);
                }
            } else {
                showNotification(data.message, 'error');
            }
        })
        .catch(error => {
            hideLoadingSpinner();
            showNotification('An error occurred. Please try again.', 'error');
        });
    }
});