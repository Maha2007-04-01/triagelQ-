/**
 * TRIAGEIQ Assessment Controller
 * Manages clinical intake validation, real-time vital sign checking,
 * character counting, and loading spinners during form submissions.
 */
document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('triageForm');
    if (!form) return;

    // Form inputs and triggers references
    const tempInput = document.getElementById('vitalTemp');
    const hrInput = document.getElementById('vitalHR');
    const dobInput = document.getElementById('dateOfBirth');
    const bpInput = document.getElementById('vitalBP');
    const spo2Input = document.getElementById('vitalSpO2');
    const notesArea = document.getElementById('additionalNotes');
    const loadingOverlay = document.getElementById('loadingOverlay');
    const submitBtn = form.querySelector('button[type="submit"]');

    // ==========================================================================
    // CHARACTER LIMIT COUNTER
    // ==========================================================================
    if (notesArea) {
        const charLimit = 500;
        const counterDiv = document.createElement('div');
        counterDiv.id = 'charCounter';
        counterDiv.className = 'small text-muted text-end mt-1';
        counterDiv.innerText = `0 / ${charLimit} characters`;
        notesArea.parentNode.appendChild(counterDiv);

        notesArea.addEventListener('input', () => {
            const length = notesArea.value.length;
            counterDiv.innerText = `${length} / ${charLimit} characters`;
            
            if (length > charLimit) {
                notesArea.value = notesArea.value.substring(0, charLimit);
                counterDiv.innerText = `${charLimit} / ${charLimit} characters`;
                counterDiv.classList.add('text-danger');
            } else {
                counterDiv.classList.remove('text-danger');
            }
        });
    }

    // ==========================================================================
    // CLINICAL VITAL VALIDATIONS
    // ==========================================================================
    const isTempValid = (val) => {
        const temp = parseFloat(val);
        return !isNaN(temp) && temp >= 90.0 && temp <= 110.0;
    };

    const isHrValid = (val) => {
        const hr = parseInt(val, 10);
        return !isNaN(hr) && hr >= 20 && hr <= 250;
    };

    const isSpO2Valid = (val) => {
        const spo2 = parseInt(val, 10);
        return !isNaN(spo2) && spo2 >= 50 && spo2 <= 100;
    };

    const isBpValid = (val) => {
        const bpRegex = /^\d{2,3}\/\d{2,3}$/;
        return bpRegex.test(val);
    };

    const isAgeValid = (val) => {
        if (!val) return true;
        const dob = new Date(val);
        const today = new Date();
        return dob <= today && dob.getFullYear() > 1900;
    };

    /**
     * Updates field CSS classes and error text based on validation success.
     */
    const validateField = (input, validatorFn, errorMsg) => {
        if (!input) return true;
        const val = input.value.trim();
        const isValid = validatorFn(val);
        
        let feedback = input.parentNode.querySelector('.invalid-feedback');
        if (!feedback) {
            feedback = document.createElement('div');
            feedback.className = 'invalid-feedback';
            input.parentNode.appendChild(feedback);
        }

        if (!isValid && val !== "") {
            input.classList.add('is-invalid');
            input.classList.remove('is-valid');
            feedback.innerText = errorMsg;
            return false;
        } else if (val !== "") {
            input.classList.remove('is-invalid');
            input.classList.add('is-valid');
            return true;
        }
        return true;
    };

    // Attach listeners for real-time validation reviews
    if (tempInput) {
        tempInput.addEventListener('input', () => {
            validateField(tempInput, isTempValid, "Body temperature must range between 90.0°F and 110.0°F.");
        });
    }

    if (hrInput) {
        hrInput.addEventListener('input', () => {
            validateField(hrInput, isHrValid, "Heart rate pulse must range between 20 and 250 BPM.");
        });
    }

    if (spo2Input) {
        spo2Input.addEventListener('input', () => {
            validateField(spo2Input, isSpO2Valid, "Oxygen Saturation (SpO2) must range between 50% and 100%.");
        });
    }

    if (bpInput) {
        bpInput.addEventListener('input', () => {
            validateField(bpInput, isBpValid, "Blood pressure format must be Systolic/Diastolic (e.g. 120/80).");
        });
    }

    if (dobInput) {
        dobInput.addEventListener('change', () => {
            validateField(dobInput, isAgeValid, "Biological date of birth cannot set in the future.");
        });
    }

    // ==========================================================================
    // RESET CONFIRMATION
    // ==========================================================================
    form.addEventListener('reset', (e) => {
        const hasInputs = Array.from(form.querySelectorAll('input, select, textarea')).some(input => {
            if (input.type === 'checkbox' || input.type === 'radio') {
                return input.checked;
            }
            return input.value !== '' && input.value !== '24' && input.type !== 'hidden';
        });

        if (hasInputs) {
            const confirmReset = confirm("Are you sure you want to clear all active symptoms and inputs?");
            if (!confirmReset) {
                e.preventDefault();
            }
        }
    });

    // ==========================================================================
    // FORM SUBMIT VALIDATION & LOADER
    // ==========================================================================
    form.addEventListener('submit', (e) => {
        let isFormValid = true;

        // Perform vital checks
        if (tempInput && !validateField(tempInput, isTempValid, "Body temperature must range between 90.0°F and 110.0°F.")) isFormValid = false;
        if (hrInput && !validateField(hrInput, isHrValid, "Heart rate pulse must range between 20 and 250 BPM.")) isFormValid = false;
        if (spo2Input && !validateField(spo2Input, isSpO2Valid, "Oxygen Saturation (SpO2) must range between 50% and 100%.")) isFormValid = false;
        if (bpInput && !validateField(bpInput, isBpValid, "Blood pressure format must be Systolic/Diastolic (e.g. 120/80).")) isFormValid = false;
        if (dobInput && !validateField(dobInput, isAgeValid, "Biological date of birth cannot set in the future.")) isFormValid = false;

        // General browser element validations
        if (!form.checkValidity() || !isFormValid) {
            e.preventDefault();
            e.stopPropagation();
            form.classList.add('was-validated');

            // Find first failing invalid field element, scroll to it, and trigger focus
            const firstInvalid = form.querySelector('.is-invalid, :invalid');
            if (firstInvalid) {
                firstInvalid.scrollIntoView({ behavior: 'smooth', block: 'center' });
                setTimeout(() => {
                    firstInvalid.focus();
                }, 400);
            }
        } else {
            // Form is fully verified. Show loader screen overlay and disable submit button
            if (submitBtn) submitBtn.disabled = true;
            if (loadingOverlay) loadingOverlay.style.display = 'flex';
        }
    });
});
