const video = document.getElementById('webcam');
const canvas = document.getElementById('snapshot');
const loginBtn = document.getElementById('login-btn');
const statusMsg = document.getElementById('status-message');
const scanOverlay = document.getElementById('scan-overlay');

// Request webcam access
async function initWebcam() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user" } });
        video.srcObject = stream;
        
        // Wait for video to load
        video.onloadedmetadata = () => {
            statusMsg.textContent = "Ready. Look at the camera.";
            loginBtn.disabled = false;
        };
    } catch (err) {
        console.error("Webcam error:", err);
        statusMsg.textContent = "Error accessing webcam.";
        statusMsg.className = "error";
    }
}

// Handle login click
loginBtn.addEventListener('click', async () => {
    // UI state updates
    loginBtn.disabled = true;
    statusMsg.textContent = "Scanning face and verifying...";
    statusMsg.className = "";
    scanOverlay.className = "scan-line";
    
    try {
        // Draw video frame to canvas
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        
        // Convert to Base64 (JPEG format for efficient transit)
        const base64Image = canvas.toDataURL('image/jpeg', 0.8);
        
        // Send request to backend
        const response = await fetch('/api/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ image_data: base64Image })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            statusMsg.textContent = `Welcome back, User ${data.uid}! Redirecting...`;
            statusMsg.className = "success";
            scanOverlay.className = "scan-line-hidden";
            
            // Redirect to dashboard after brief pause
            setTimeout(() => {
                window.location.href = "/dashboard.html";
            }, 1500);
        } else {
            statusMsg.textContent = data.detail || "Authentication complete.";
            statusMsg.className = "error";
            scanOverlay.className = "scan-line-hidden";
            loginBtn.disabled = false;
        }
        
    } catch (err) {
        console.error("Login error:", err);
        statusMsg.textContent = "Network error occurred.";
        statusMsg.className = "error";
        scanOverlay.className = "scan-line-hidden";
        loginBtn.disabled = false;
    }
});

// Start initialization
initWebcam();
