
document.addEventListener("DOMContentLoaded", () => {
    const searchInput = document.getElementById("searchBox");
    const suggsnBox = document.getElementById("suggestions");
    let debounceTimer;

    // Hide suggestions when clicking outside
    document.addEventListener("click", (e) => {
        if (!searchInput.contains(e.target) && !suggsnBox.contains(e.target)) {
            suggsnBox.style.display = "none";
        }
    });

    searchInput.addEventListener("input", async () => {
        const query = searchInput.value.trim();  // Fixed: using value instead of ariaValueMax
        
        clearTimeout(debounceTimer);  // Clear previous timer

        if (!query || query.length < 2) {
            suggsnBox.style.display = "none";
            return;
        }

        // Debounce the API call
        debounceTimer = setTimeout(async () => {
            try {
                const response = await fetch(`/search_suggestions?query=${encodeURIComponent(query)}`);
                const result = await response.json();

                suggsnBox.innerHTML = "";
                
                if (result.length > 0) {
                    result.forEach(title => {
                        const li = document.createElement("li");
                        li.classList.add("list-group-item", "list-group-item-action");
                        li.textContent = title;

                        li.addEventListener("click", () => {
                            searchInput.value = title;    // Fill input space
                            suggsnBox.style.display = "none";  // Hide suggestions
                            searchInput.closest('form').submit();  // Submit the form
                        });

                        suggsnBox.appendChild(li);
                    });
                    suggsnBox.style.display = "block";
                } else {
                    suggsnBox.style.display = "none";
                }
            } catch (err) {
                console.error("Error fetching suggestions:", err);
                suggsnBox.style.display = "none";
            }
        }, 300);  // Wait 300ms after last keypress before making API call
    });
}); 
