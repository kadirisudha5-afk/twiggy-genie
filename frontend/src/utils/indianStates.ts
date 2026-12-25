export const INDIAN_STATES: readonly string[] = [
  "Andhra Pradesh",
  "Arunachal Pradesh",
  "Assam",
  "Bihar",
  "Chhattisgarh",
  "Goa",
  "Gujarat",
  "Haryana",
  "Himachal Pradesh",
  "Jharkhand",
  "Karnataka",
  "Kerala",
  "Madhya Pradesh",
  "Maharashtra",
  "Manipur",
  "Meghalaya",
  "Mizoram",
  "Nagaland",
  "Odisha",
  "Punjab",
  "Rajasthan",
  "Sikkim",
  "Tamil Nadu",
  "Telangana",
  "Tripura",
  "Uttar Pradesh",
  "Uttarakhand",
  "West Bengal",
];

export const INDIAN_UNION_TERRITORIES: readonly string[] = [
  "Andaman and Nicobar Islands",
  "Chandigarh",
  "Dadra and Nagar Haveli and Daman and Diu",
  "Delhi",
  "Jammu and Kashmir",
  "Ladakh",
  "Lakshadweep",
  "Puducherry",
];

export const INDIAN_STATES_AND_UTS: readonly string[] = [
  ...INDIAN_STATES,
  ...INDIAN_UNION_TERRITORIES,
];

export interface DeliveryAddressFormState {
  full_name: string;
  mobile_number: string;
  house_number: string;
  street_name: string;
  locality: string;
  landmark: string;
  city: string;
  district: string;
  state: string;
  pin_code: string;
}

export type DeliveryAddressFieldErrors = Partial<
  Record<keyof DeliveryAddressFormState, string>
>;

export function validateIndianMobile(value: string): boolean {
  const compact = value.trim().replace(/[\s\-().]+/g, "");
  return /^(?:\+91)?[6-9]\d{9}$/.test(compact);
}

export function validatePinCode(value: string): boolean {
  return /^[1-9]\d{5}$/.test(value.trim());
}

export function validateDeliveryAddressForm(
  values: DeliveryAddressFormState
): DeliveryAddressFieldErrors {
  const errors: DeliveryAddressFieldErrors = {};

  const fullName = values.full_name.trim();
  if (!fullName) {
    errors.full_name = "Please enter your full name.";
  } else if (fullName.length < 2) {
    errors.full_name = "Full name must be at least 2 characters.";
  }

  if (!validateIndianMobile(values.mobile_number)) {
    errors.mobile_number = "Please enter a valid mobile number.";
  }

  if (!values.house_number.trim()) {
    errors.house_number = "Please enter your house or flat number.";
  }

  if (!values.street_name.trim()) {
    errors.street_name = "Please enter your street name.";
  }

  if (!values.locality.trim()) {
    errors.locality = "Please enter your village or area.";
  }

  const city = values.city.trim();
  if (!city) {
    errors.city = "Please enter your city or town.";
  } else if (city.length < 2) {
    errors.city = "City or town must be at least 2 characters.";
  }

  const district = values.district.trim();
  if (!district) {
    errors.district = "Please enter your district.";
  } else if (district.length < 2) {
    errors.district = "District must be at least 2 characters.";
  }

  if (!INDIAN_STATES_AND_UTS.includes(values.state.trim())) {
    errors.state = "Please select your state.";
  }

  if (!validatePinCode(values.pin_code)) {
    errors.pin_code = "Please enter a valid 6-digit PIN code.";
  }

  return errors;
}
