(() => {
  const form = document.getElementById('location-form');
  if (!form) return;

  const cityFields = document.getElementById('city-fields');
  const coordinateFields = document.getElementById('coordinate-fields');
  const modeInputs = form.querySelectorAll('input[name="location_mode"]');
  const cityInput = form.querySelector('input[name="city"]');
  const latInput = form.querySelector('input[name="latitude"]');
  const lonInput = form.querySelector('input[name="longitude"]');

  function updateMode() {
    const mode = form.querySelector('input[name="location_mode"]:checked')?.value || 'city';
    cityFields.classList.toggle('hidden', mode !== 'city');
    coordinateFields.classList.toggle('hidden', mode !== 'coordinates');
    cityInput.required = mode === 'city';
    latInput.required = mode === 'coordinates';
    lonInput.required = mode === 'coordinates';
  }

  modeInputs.forEach((input) => input.addEventListener('change', updateMode));
  updateMode();
})();
