// Main JavaScript for the Study Assistant application

document.addEventListener('DOMContentLoaded', function() {
    // Tab switching functionality
    const tabs = document.querySelectorAll('.tab');
    const tabContents = document.querySelectorAll('.tab-content');
    
    if (tabs.length > 0) {
        tabs.forEach(tab => {
            tab.addEventListener('click', () => {
                // Remove active class from all tabs and contents
                tabs.forEach(t => t.classList.remove('active'));
                tabContents.forEach(content => content.classList.remove('active'));
                
                // Add active class to clicked tab and corresponding content
                tab.classList.add('active');
                const contentId = tab.getAttribute('data-tab');
                document.getElementById(contentId).classList.add('active');
            });
        });
    }
    
    // Flashcard flipping functionality
    const flashcards = document.querySelectorAll('.flashcard');
    
    if (flashcards.length > 0) {
        flashcards.forEach(card => {
            card.addEventListener('click', () => {
                card.classList.toggle('flipped');
            });
        });
    }
    
    // Chat form submission
    const chatForm = document.getElementById('chat-form');
    
    if (chatForm) {
        chatForm.addEventListener('submit', function(e) {
            const messageInput = document.getElementById('message-input');
            
            if (!messageInput.value.trim()) {
                e.preventDefault();
                return;
            }
            
            // Show loading spinner
            const chatMessages = document.querySelector('.chat-messages');
            const loadingSpinner = document.createElement('div');
            loadingSpinner.className = 'spinner';
            loadingSpinner.id = 'chat-loading';
            chatMessages.appendChild(loadingSpinner);
            
            // Scroll to bottom of chat
            chatMessages.scrollTop = chatMessages.scrollHeight;
        });
    }
    
    // Auto-scroll chat to bottom on load
    const chatMessages = document.querySelector('.chat-messages');
    if (chatMessages) {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
    
    // Study planner time calculation
    const timeInput = document.getElementById('time');
    const timeUnitSelect = document.getElementById('time_unit');
    const subtopicItems = document.querySelectorAll('.subtopic-item');
    
    function updateAvailability() {
        if (!timeInput || !timeUnitSelect || subtopicItems.length === 0) return;
        
        const timeValue = parseInt(timeInput.value) || 0;
        const timeUnit = timeUnitSelect.value;
        
        // Convert to minutes
        let totalMinutesAvailable = timeValue;
        if (timeUnit === 'hours') {
            totalMinutesAvailable *= 60;
        } else if (timeUnit === 'days') {
            totalMinutesAvailable *= 24 * 60;
        }
        
        // Update each subtopic's availability status
        subtopicItems.forEach(item => {
            const timeEstimate = parseInt(item.getAttribute('data-time')) || 0;
            const statusIndicator = item.querySelector('.availability-indicator');
            
            if (statusIndicator) {
                if (timeEstimate <= totalMinutesAvailable) {
                    statusIndicator.textContent = '✓';
                    statusIndicator.style.color = 'var(--success-color)';
                    item.classList.remove('unavailable');
                } else {
                    statusIndicator.textContent = '✗';
                    statusIndicator.style.color = 'var(--error-color)';
                    item.classList.add('unavailable');
                }
            }
        });
    }
    
    // Add event listeners for time input changes
    if (timeInput && timeUnitSelect) {
        timeInput.addEventListener('input', updateAvailability);
        timeUnitSelect.addEventListener('change', updateAvailability);
        
        // Initial calculation
        updateAvailability();
    }
});

