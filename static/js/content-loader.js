// JavaScript for dynamic content loading
document.addEventListener('DOMContentLoaded', function() {
    // Check if we're on the subtopic page
    const subtopicContainer = document.querySelector('.content-section');
    if (!subtopicContainer) return;
    
    // Get unit and subtopic from URL
    const pathParts = window.location.pathname.split('/');
    if (pathParts.length < 4) return;
    
    const unit = pathParts[2];
    const subtopic = pathParts[3];
    
    // Function to check content generation status
    function checkContentStatus() {
        fetch(`/api/content_status?unit=${encodeURIComponent(unit)}&subtopic=${encodeURIComponent(subtopic)}`)
            .then(response => response.json())
            .then(data => {
                // Update flashcards if available
                if (data.flashcards && !document.querySelector('#flashcards .flashcard')) {
                    loadContent('flashcards');
                }
                
                // Update mnemonics if available
                if (data.mnemonics && document.querySelector('#mnemonics .spinner')) {
                    loadContent('mnemonics');
                }
                
                // Update explanation if available
                if (data.explanation && document.querySelector('#explanation .spinner')) {
                    loadContent('explanation');
                }
                
                // Continue polling if any content is still generating
                if (!data.flashcards || !data.mnemonics || !data.explanation) {
                    setTimeout(checkContentStatus, 3000);
                }
            })
            .catch(error => {
                console.error('Error checking content status:', error);
                setTimeout(checkContentStatus, 5000);
            });
    }
    
    // Function to load content
    function loadContent(contentType) {
        fetch(`/api/content?unit=${encodeURIComponent(unit)}&subtopic=${encodeURIComponent(subtopic)}&type=${contentType}`)
            .then(response => response.json())
            .then(data => {
                const contentContainer = document.getElementById(contentType);
                
                if (contentType === 'flashcards') {
                    // Remove spinner
                    const spinner = contentContainer.querySelector('.spinner');
                    const loadingText = contentContainer.querySelector('p');
                    if (spinner) spinner.remove();
                    if (loadingText) loadingText.remove();
                    
                    // Add flashcards
                    const flashcardsHtml = data.content.map(card => `
                        <div class="flashcard">
                            <div class="flashcard-front">
                                <p>${card.front}</p>
                            </div>
                            <div class="flashcard-back">
                                <p>${card.back}</p>
                            </div>
                        </div>
                    `).join('');
                    
                    contentContainer.innerHTML = `<h3>Flashcards</h3>${flashcardsHtml}`;
                    
                    // Add click event to flashcards
                    document.querySelectorAll('.flashcard').forEach(card => {
                        card.addEventListener('click', () => {
                            card.classList.toggle('flipped');
                        });
                    });
                } else {
                    // For mnemonics and explanation
                    contentContainer.innerHTML = `<h3>${contentType.charAt(0).toUpperCase() + contentType.slice(1)}</h3>
                        <div class="glass-card">${data.content}</div>`;
                }
            })
            .catch(error => {
                console.error(`Error loading ${contentType}:`, error);
            });
    }
    
    // Start checking for content
    checkContentStatus();
});

