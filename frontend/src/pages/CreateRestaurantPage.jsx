import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, ApiError } from "../api";
import FormField from "../components/FormField.jsx";
import styles from "./CreateRestaurantPage.module.css";

const INITIAL = {
  restaurant_name: "",
  cuisine_type: "",
  location: "",
  description: "",
  latitude: "",
  longitude: "",
};

export default function CreateRestaurantPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState(INITIAL);
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  function update(field) {
    return (e) => {
      setForm((f) => ({ ...f, [field]: e.target.value }));
      setErrors((er) => ({ ...er, [field]: "" }));
    };
  }

  function validate() {
    const errs = {};
    if (!form.restaurant_name.trim()) errs.restaurant_name = "Name is required.";
    if (form.restaurant_name.length > 255) errs.restaurant_name = "Max 255 characters.";
    if (form.cuisine_type.length > 100) errs.cuisine_type = "Max 100 characters.";
    if (form.location.length > 255) errs.location = "Max 255 characters.";
    if (form.description.length > 2000) errs.description = "Max 2000 characters.";
    if (form.latitude && (isNaN(form.latitude) || form.latitude < -90 || form.latitude > 90))
      errs.latitude = "Must be between -90 and 90.";
    if (form.longitude && (isNaN(form.longitude) || form.longitude < -180 || form.longitude > 180))
      errs.longitude = "Must be between -180 and 180.";
    return errs;
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setServerError("");
    const errs = validate();
    if (Object.keys(errs).length) { setErrors(errs); return; }

    const payload = { restaurant_name: form.restaurant_name.trim() };
    if (form.cuisine_type.trim()) payload.cuisine_type = form.cuisine_type.trim();
    if (form.location.trim()) payload.location = form.location.trim();
    if (form.description.trim()) payload.description = form.description.trim();
    if (form.latitude !== "") payload.latitude = parseFloat(form.latitude);
    if (form.longitude !== "") payload.longitude = parseFloat(form.longitude);

    setSubmitting(true);
    try {
      const restaurant = await api.post("/restaurants", payload);
      navigate(`/restaurants/${restaurant.restaurant_id}`);
    } catch (err) {
      setServerError(
        err instanceof ApiError && err.status === 403
          ? "Only merchants and administrators can create restaurants."
          : "Could not create restaurant. Please try again."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className={styles.wrap}>
      <h1 className={styles.heading}>Add a Restaurant</h1>
      <div className={styles.card}>
        <form onSubmit={handleSubmit} noValidate>
          <FormField
            label="Restaurant name *"
            id="restaurant_name"
            value={form.restaurant_name}
            onChange={update("restaurant_name")}
            error={errors.restaurant_name}
          />
          <FormField
            label="Cuisine type"
            id="cuisine_type"
            value={form.cuisine_type}
            onChange={update("cuisine_type")}
            error={errors.cuisine_type}
          />
          <FormField
            label="Location"
            id="location"
            value={form.location}
            onChange={update("location")}
            error={errors.location}
          />

          <div className={styles.field}>
            <label htmlFor="description" className={styles.label}>Description</label>
            <textarea
              id="description"
              className={styles.textarea}
              value={form.description}
              onChange={update("description")}
              rows={4}
            />
            {errors.description && <p className={styles.error}>{errors.description}</p>}
          </div>

          <div className={styles.row}>
            <FormField
              label="Latitude"
              id="latitude"
              type="number"
              value={form.latitude}
              onChange={update("latitude")}
              error={errors.latitude}
            />
            <FormField
              label="Longitude"
              id="longitude"
              type="number"
              value={form.longitude}
              onChange={update("longitude")}
              error={errors.longitude}
            />
          </div>

          {serverError && <p className={styles.serverError}>{serverError}</p>}

          <button type="submit" className={styles.submit} disabled={submitting}>
            {submitting ? "Creating…" : "Create restaurant"}
          </button>
        </form>
      </div>
    </div>
  );
}
