const video = document.getElementById('webcam');
const canvas = document.getElementById('snapshot');
const loginbtn = document.getElementById('login-btn');
const statusmsg = document.getElementById('status-message');
const scanoverlay = document.getElementById('scan-overlay');

// Request webcam access
async function initWebcam() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user" } });
        video.srcObject = stream;
        
        // Wait for video to load before enabling user interaction
        video.onloadedmetadata = () => {
            statusmsg.textContent = "Ready. Look at the camera.";
            loginbtn.disabled = false;
        };
    } catch (err) {
        console.error("Webcam error:", err);
        statusmsg.textContent = "Error accessing webcam.";
        statusmsg.className = "error";
    }
}

// Handle login click
loginbtn.addEventListener('click', async () => {
    // UI state updates
    loginbtn.disabled = true;
    statusmsg.textContent = "Scanning face and verifying...";
    statusmsg.className = "";
    scanoverlay.className = "scan-line";
    
    try {
        // Draw video frame to canvas
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        
        // Convert to Base64 (JPEG format for efficient transit)
        const base64image = canvas.toDataURL('image/jpeg', 0.8);
        
        // Send request to backend
        const response = await fetch('/api/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ image_data: base64image })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            statusmsg.textContent = `Welcome back, User ${data.uid}! Redirecting...`;
            statusmsg.className = "success";
            scanoverlay.className = "scan-line-hidden";
            
            // Redirect to dashboard after brief pause
            setTimeout(() => {
                window.location.href = "/dashboard.html";
            }, 1500);
        } else {
            statusmsg.textContent = data.detail || "Authentication complete.";
            statusmsg.className = "error";
            scanoverlay.className = "scan-line-hidden";
            loginbtn.disabled = false;
        }
        
    } catch (err) {
        console.error("Login error:", err);
        statusmsg.textContent = "Network error occurred.";
        statusmsg.className = "error";
        scanoverlay.className = "scan-line-hidden";
        loginbtn.disabled = false;
    }
});

// Start initialization
initWebcam();
