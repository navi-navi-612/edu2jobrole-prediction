
// Global variables
let selectedSkills = [];
let predictionSkills = [];

// JWT Token management
function getToken() {
    return localStorage.getItem('token');
}

function setToken(token) {
    localStorage.setItem('token', token);
}

function removeToken() {
    localStorage.removeItem('token');
}

// API Helper
async function apiCall(endpoint, method = 'GET', data = null) {
    const headers = {
        'Content-Type': 'application/json',
    };

    const token = getToken();
    if (token) {
        headers['Authorization'] = 'Bearer ${token}';  // template literal fix here too
    }

    const config = {
        method,
        headers,
    };

    if (data) {
        config.body = JSON.stringify(data);
    }

    try {
        const response = await fetch(endpoint, config);
        return await response.json();
    } catch (error) {
        console.error('API Error:', error);
        return { success: false, message: 'Network error' };
    }
}

// Skills Management
function addSkill(skillsArray, tagsContainer, inputId) {
    const input = document.getElementById(inputId);
    const skill = input.value.trim();

    if (skill && !skillsArray.includes(skill)) {
        skillsArray.push(skill);
        updateSkillsDisplay(skillsArray, tagsContainer);
        input.value = '';
    }
}

function removeSkill(skillsArray, tagsContainer, skill) {
    const index = skillsArray.indexOf(skill);
    if (index > -1) {
        skillsArray.splice(index, 1);
        updateSkillsDisplay(skillsArray, tagsContainer);
    }
}

function updateSkillsDisplay(skillsArray, tagsContainer) {
    tagsContainer.innerHTML = '';
    skillsArray.forEach(skill => {
        const tag = document.createElement('span');
        tag.className = 'skill-tag';
        tag.innerHTML = `
            ${skill}
            <span class="remove-skill" onclick="removeSkill('${skillsArray === selectedSkills ? 'selectedSkills' : 'predictionSkills'}, document.getElementById('${tagsContainer.id}'), '${skill}')">&times;</span>
        `;
        tagsContainer.appendChild(tag);
    });
}

// Registration Form
document.addEventListener('DOMContentLoaded', function() {
    // Skills input for registration
    const skillInput = document.getElementById('skillInput');
    const skillsTags = document.getElementById('skillsTags');

    if (skillInput && skillsTags) {
        skillInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                addSkill(selectedSkills, skillsTags, 'skillInput');
            }
        });
    }

    // Skills input for prediction
    const predictionSkillInput = document.getElementById('predictionSkillInput');
    const predictionSkillsTags = document.getElementById('predictionSkillsTags');

    if (predictionSkillInput && predictionSkillsTags) {
        predictionSkillInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                addSkill(predictionSkills, predictionSkillsTags, 'predictionSkillInput');
            }
        });
    }

    // Register Form
    const registerForm = document.getElementById('registerForm');
    if (registerForm) {
       registerForm.addEventListener('submit', async function(e) {
           e.preventDefault();

           const formData = new FormData(registerForm);
           const data = Object.fromEntries(formData.entries());

           // Password validation
           if (data.password !== data.confirmPassword) {
              showAlert('Passwords do not match!', 'danger');
              return;
           }

           if (data.password.length < 6) {
               showAlert('Password must be at least 6 characters long!', 'danger');
               return;
           }

           const button = registerForm.querySelector('button[type="submit"]');
           const originalText = button.innerHTML;
           button.innerHTML = '<div class="loading"></div> Creating Account...';
           button.disabled = true;

           const result = await apiCall('/api/register', 'POST', data);

           if (result.success) {
               showAlert('Registration successful! Please login.', 'success');
               setTimeout(() => {
                  window.location.href = '/login';
                }, 2000);
           } else {
               showAlert(result.message, 'danger');
           }

           button.innerHTML = originalText;
           button.disabled = false;
       });
    }

    // Login Form
    const loginForm = document.getElementById('loginForm');
    if (loginForm) {
        loginForm.addEventListener('submit', async function(e) {
            e.preventDefault();

            const formData = new FormData(loginForm);
            const data = Object.fromEntries(formData.entries());

            const button = loginForm.querySelector('button[type="submit"]');
            const originalText = button.innerHTML;
            button.innerHTML = '<div class="loading"></div> Signing In...';
            button.disabled = true;

            const result = await apiCall('/api/login', 'POST', data);

            if (result.success) {
                localStorage.setItem('token', result.token);
                showAlert('Login successful!', 'success');
                setTimeout(() => {
                    window.location.href = result.redirect; // Use redirect from API
                }, 1000);
            } else {
                showAlert(result.message, 'danger');
            }

            button.innerHTML = originalText;
            button.disabled = false;
        });
    }

    // Prediction Form
    const predictionForm = document.getElementById('predictionForm');
    if (predictionForm) {
        predictionForm.addEventListener('submit', async function(e) {
            e.preventDefault();

            const formData = new FormData(predictionForm);
            const data = Object.fromEntries(formData.entries());
            data.skills = predictionSkills;

            const button = predictionForm.querySelector('button[type="submit"]');
            const originalText = button.innerHTML;
            button.innerHTML = '<div class="loading"></div> Predicting...';
            button.disabled = true;

            const result = await apiCall('/api/predict', 'POST', data);

            if (result.success) {
                document.getElementById('predictedRole').textContent = result.prediction;
                document.getElementById('predictionConfidence').textContent = result.confidence;
                document.getElementById('predictionResult').style.display = 'block';

                // Refresh history
                loadPredictionHistory();

                // Reset form
                predictionForm.reset();
                predictionSkills = [];
                updateSkillsDisplay(predictionSkills, predictionSkillsTags);
            } else {
                showAlert(result.message, 'danger');
            }

            button.innerHTML = originalText;
            button.disabled = false;
        });
    }

    // Load dashboard data
    if (window.location.pathname === '/dashboard') {
        loadUserProfile();
        loadPredictionHistory();
    }
});

// Load user profile
async function loadUserProfile() {
    const result = await apiCall('/api/profile');
    if (result.success) {
        document.getElementById('userName').textContent =
            '${result.user.firstName} ${result.user.lastName}'; // <-- fixed backticks
        document.getElementById('userEmail').textContent = result.user.email;
    }
}

// Load prediction history
async function loadPredictionHistory() {
    const result = await apiCall('/api/prediction-history');
    const tbody = document.getElementById('historyTableBody');

    if (result.success && result.history.length > 0) {
        tbody.innerHTML = '';
        result.history.forEach(pred => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${pred.date}</td>
                <td>${pred.degree}</td>
                <td>${pred.major}</td>
                <td>${pred.cgpa}</td>
                <td><span class="badge bg-primary">${pred.predictedRole}</span></td>
                <td>${pred.confidence}</td>
            `;
            tbody.appendChild(row);
        });
    } else {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center">No predictions yet</td></tr>';
    }
}

// Show alert
function showAlert(message, type) {
    const alert = document.createElement('div');
    alert.className = 'alert alert-${type} alert-dismissible fade show position-fixed';
    alert.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
    alert.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    document.body.appendChild(alert);

    setTimeout(() => {
        alert.remove();
    }, 5000);
}

// Logout
function logout() {
    removeToken();
    localStorage.removeItem('user');
    window.location.href = '/';
}

// Check authentication
function checkAuth() {
    const token = getToken();
    const protectedRoutes = ['/dashboard', '/profile'];

    if (protectedRoutes.includes(window.location.pathname) && !token) {
        window.location.href = '/login';
    }
}

// Initialize
checkAuth();