// -----------------------------
// Elements
// -----------------------------
const ingredientNames = [
  "Tomato", "Potato", "Carrot", "Broccoli", "Capsicum", "Brinjal",
  "Radish", "Cucumber", "Pumpkin", "Papaya", "Cabbage", "Bitter_Gourd",
  "Cauliflower", "Bean", "Bottle_Gourd"
];

const ingredientListDiv = document.getElementById("ingredientList");
const generateBtn = document.getElementById("generateBtn");
const imageUpload = document.getElementById("imageUpload");
const output = document.getElementById("output");
const captureBtn = document.getElementById("captureBtn");
const video = document.getElementById("video");
const canvas = document.getElementById("canvas");

// Create preview container
const previewDiv = document.createElement("div");
previewDiv.id = "previewDiv";
document.querySelector(".upload-section").appendChild(previewDiv);

let stream = null;

// -----------------------------
// Populate ingredient checkboxes
// -----------------------------
ingredientNames.forEach(name => {
  const div = document.createElement("div");
  div.innerHTML = `<input type="checkbox" value="${name}" id="${name}"><label for="${name}">${name}</label>`;
  ingredientListDiv.appendChild(div);
});

// Limit selection to 15
ingredientListDiv.addEventListener("change", () => {
  const checked = [...document.querySelectorAll("#ingredientList input:checked")];
  if (checked.length > 15) {
    alert("You can select a maximum of 15 ingredients.");
    checked[checked.length - 1].checked = false;
  }
});

// -----------------------------
// Webcam functions
// -----------------------------
async function startCamera() {
  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: true });
    video.srcObject = stream;
    video.style.display = "block";
  } catch (err) {
    alert("Could not access camera: " + err.message);
  }
}

function stopCamera() {
  if (stream) {
    stream.getTracks().forEach(track => track.stop());
    video.srcObject = null;
    video.style.display = "none";
    stream = null;
  }
}

captureBtn.addEventListener("click", async () => {
  if (!stream) {
    await startCamera();
    return;
  }

  // Make sure video is ready
  if (video.videoWidth === 0 || video.videoHeight === 0) {
    alert("Camera not ready yet, try again.");
    return;
  }

  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);

  canvas.toBlob(blob => {
    if (!blob) {
      alert("Failed to capture image.");
      return;
    }

    const file = new File([blob], `capture_${Date.now()}.png`, { type: "image/png" });

    // Add to input.files
    const dataTransfer = new DataTransfer();
    [...imageUpload.files].forEach(f => dataTransfer.items.add(f));
    dataTransfer.items.add(file);
    imageUpload.files = dataTransfer.files;

    // Preview image
    addImagePreview(file);
  }, "image/png");
});

// -----------------------------
// Image preview
// -----------------------------
imageUpload.addEventListener("change", () => {
  previewDiv.innerHTML = ""; // clear previews
  [...imageUpload.files].forEach(file => addImagePreview(file));
});

function addImagePreview(file) {
  const img = document.createElement("img");
  img.width = 100;
  img.style.margin = "0.2rem";

  const objectURL = URL.createObjectURL(file);
  img.src = objectURL;

  img.onload = () => URL.revokeObjectURL(objectURL); // free memory
  img.onerror = () => {
    img.alt = "Failed to load image";
    img.style.border = "2px solid red";
  };

  previewDiv.appendChild(img);
}

// -----------------------------
// Generate recipe
// -----------------------------
generateBtn.addEventListener("click", async () => {
  output.textContent = "Processing...";

  const formData = new FormData();

  // Add images
  [...imageUpload.files].forEach(file => formData.append("files", file));

  // Add selected ingredients
  const selectedIngredients = [...document.querySelectorAll("#ingredientList input:checked")].map(cb => cb.value);
  formData.append("selected_ingredients", selectedIngredients.join(","));

  try {
    const response = await fetch("http://127.0.0.1:8000/generate-recipe", { method: "POST", body: formData });
    if (!response.ok) throw new Error(response.statusText);

    const data = await response.json();

    output.textContent =
      "Combined ingredients (image + selected):\n" + data.ingredients.join(", ") +
      "\n\nRecipe:\n" + data.recipe;

  } catch (err) {
    output.textContent = "Error: " + err.message;
  }
});
