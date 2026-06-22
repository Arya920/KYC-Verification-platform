const demoData = {
    clean: {
        first_name: "Sarah",
        last_name: "Jenkins",
        date_of_birth: "1990-05-15",
        nationality: "United States",
        email: "sarah.j@example.com",
        phone: "+1 555 0192 384",
        address: "123 Tech Lane",
        city: "San Francisco",
        country: "USA",
        employer: "TechCorp Inc.",
        declared_income: 120000,
        document_type: "passport",
        document_number: "P12345678"
    },
    amber: {
        first_name: "Elena",
        last_name: "Rostova",
        date_of_birth: "1968-08-22",
        nationality: "Bulgaria",
        email: "elena.r@gov.bg",
        phone: "+359 88 123 4567",
        address: "45 Vitosha Blvd",
        city: "Sofia",
        country: "Bulgaria",
        employer: "Government of Bulgaria",
        declared_income: 85000,
        document_type: "national_id",
        document_number: "B98765432"
    },
    red: {
        first_name: "Alexey",
        last_name: "Volkov",
        date_of_birth: "1975-04-12",
        nationality: "Russia",
        email: "av@securemail.ch",
        phone: "+7 999 123 45 67",
        address: "Apt 42, Tverskaya St",
        city: "Moscow",
        country: "Russia",
        employer: "Self Employed",
        declared_income: 450000,
        document_type: "passport",
        document_number: "R11223344"
    }
};

function selectScenario(scenario) {
    // Update UI
    document.querySelectorAll('.demo-option').forEach(el => el.classList.remove('selected'));
    document.querySelector(`.demo-option[data-scenario="${scenario}"]`).classList.add('selected');
    
    // Update hidden input
    document.getElementById('demo_scenario').value = scenario;
    
    // Fill form
    const data = demoData[scenario];
    for (const [key, value] of Object.entries(data)) {
        const el = document.getElementById(key);
        if (el) el.value = value;
    }
}

// Initialize with clean scenario
document.addEventListener('DOMContentLoaded', () => {
    selectScenario('clean');
});

document.getElementById('onboardingForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const btn = document.getElementById('submitBtn');
    btn.disabled = true;
    btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Initializing AI...';
    
    const payload = {
        first_name: document.getElementById('first_name').value,
        last_name: document.getElementById('last_name').value,
        date_of_birth: document.getElementById('date_of_birth').value,
        nationality: document.getElementById('nationality').value,
        email: document.getElementById('email').value,
        phone: document.getElementById('phone').value,
        address: document.getElementById('address').value,
        city: document.getElementById('city').value,
        country: document.getElementById('country').value,
        employer: document.getElementById('employer').value,
        declared_income: parseFloat(document.getElementById('declared_income').value),
        document_type: document.getElementById('document_type').value,
        document_number: document.getElementById('document_number').value,
        demo_scenario: document.getElementById('demo_scenario').value
    };

    try {
        const response = await fetch('/api/cases', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        
        if (!response.ok) throw new Error('Submission failed');
        
        const data = await response.json();
        // Redirect to processing view
        window.location.href = `/processing.html?case_id=${data.case_id}`;
    } catch (error) {
        console.error(error);
        alert('Error submitting form. Is the backend running?');
        btn.disabled = false;
        btn.innerHTML = 'Submit & Start Verification <i class="fa-solid fa-arrow-right"></i>';
    }
});
