const orderForm = document.querySelector('#order-form');
const feedback = document.querySelector('#order-feedback');
const submitButton = orderForm.querySelector('button[type="submit"]');
const buyerFields = [orderForm.elements.buyer_name, orderForm.elements.buyer_email];

function showFieldError(input, message = '') {
  const error = document.getElementById(`${input.id}-error`);
  error.textContent = message;
  error.hidden = !message;
  if (message) {
    input.setAttribute('aria-invalid', 'true');
  } else {
    input.removeAttribute('aria-invalid');
  }
}

for (const input of buyerFields) {
  input.addEventListener('input', () => showFieldError(input));
}

orderForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  const formData = new FormData(orderForm);
  const order = {
    product_id: formData.get('product_id'),
    buyer_name: formData.get('buyer_name'),
    buyer_email: formData.get('buyer_email'),
  };

  submitButton.disabled = true;
  feedback.textContent = 'Criando seu pedido…';
  buyerFields.forEach((input) => showFieldError(input));

  try {
    const response = await fetch(orderForm.action, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': formData.get('csrfmiddlewaretoken'),
      },
      body: JSON.stringify(order),
    });
    const result = await response.json();
    if (!response.ok) {
      feedback.textContent = result.error || 'Não foi possível criar o pedido. Tente novamente.';
      for (const input of buyerFields) {
        showFieldError(input, result.fields?.[input.name]?.join(' '));
      }
      buyerFields.find((input) => input.hasAttribute('aria-invalid'))?.focus();
      return;
    }
    window.location.assign(result.page_url);
  } catch {
    feedback.textContent = 'Não foi possível criar o pedido. Tente novamente.';
  } finally {
    submitButton.disabled = false;
  }
});
