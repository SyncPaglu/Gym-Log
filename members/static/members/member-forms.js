document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector(".member-form-card");
  const planInputs = document.querySelectorAll(
    'input[name="plan_duration"]',
  );
  const paidAmount = document.getElementById("id_paid_amount");
  const totalFee = document.getElementById("id_total_fee");
  const remainingAmount = document.getElementById("id_remaining_amount");
  const remainingDays = document.getElementById("remaining-days");

  if (
    !form ||
    !paidAmount ||
    !totalFee ||
    !remainingAmount ||
    !remainingDays
  ) {
    return;
  }

  const planDays = {
    "3 months": 90,
    "6 months": 180,
    "1 year": 365,
  };
  const planFees = {
    "3 months": 4900,
    "6 months": 8000,
    "1 year": 14000,
  };
  const currentPlan = form.dataset.currentPlan;
  const currentDays = Number(form.dataset.currentDays);

  function updatePlan(resetDays) {
    const selectedPlan = document.querySelector(
      'input[name="plan_duration"]:checked',
    )?.value;
    const fee = planFees[selectedPlan];

    if (fee !== undefined) {
      totalFee.value = fee.toFixed(2);
      remainingAmount.value = Math.max(
        fee - (Number(paidAmount.value) || 0),
        0,
      ).toFixed(2);
    }

    if (resetDays || selectedPlan !== currentPlan) {
      remainingDays.value = planDays[selectedPlan] ?? currentDays;
    } else {
      remainingDays.value = currentDays;
    }
  }

  planInputs.forEach((input) => {
    input.addEventListener("change", () => updatePlan(true));
  });
  paidAmount.addEventListener("input", () => updatePlan(false));
  updatePlan(false);
});
