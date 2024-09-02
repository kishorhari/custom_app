document.addEventListener('DOMContentLoaded', function() {
    // Get all collapsible elements
    var coll = document.getElementsByClassName("collapsible");
    for (var i = 0; i < coll.length; i++) {
        coll[i].addEventListener("click", function() {
            // Toggle the active class
            this.classList.toggle("active");
            // Toggle the display of the content
            var content = this.nextElementSibling;
            if (content.style.display === "block") {
                content.style.display = "none";
            } else {
                content.style.display = "block";
                // Load children only for the parent collapsible
                if (!this.classList.contains('load-children')) {
                    loadChildren(content);
                }
            }
        });
    }

    // Attach click event for the load button
    var loadButtons = document.getElementsByClassName("load-children");
    for (var i = 0; i < loadButtons.length; i++) {
        loadButtons[i].addEventListener("click", function() {
            var content = this.nextElementSibling;
            loadChildren(content);
        });
    }
});

function loadChildren(content) {
    // Get the category ID from the input field
    var categoryInput = content.querySelector('input[name="category-id-bsa"]');
    var category = categoryInput ? categoryInput.value : null;

    if (!category) {
        console.error('Category ID not found');
        return;
    }

    console.log("Category ID:", category);

    // Replace 'YOUR_API_ENDPOINT' with your actual API endpoint
    var apiEndpoint = `https://aksum.proeffico.com/getAllParmeters?type=${category}`;
    
    fetch(apiEndpoint, {
        mode: 'cors',   
        headers: {
            'Access-Control-Allow-Origin': '*'
        }
    })
    .then(response => response.json())
    .then(data => {
        // Find the child content container
        var childContent = content.querySelector(`.child-content[data-category="${category.toLowerCase()}"]`);
        if (!childContent) return;

        // Clear existing content
        childContent.innerHTML = '';
        // Loop through the data and create child elements
        data.forEach(child => {
            var childElement = document.createElement('div');
            childElement.innerText = child.name; // Customize as needed
            childContent.appendChild(childElement);
        });
    })
    .catch(error => console.error('Error loading children:', error));
}
