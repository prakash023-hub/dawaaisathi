// Copy to firebase-config.js (ignored by git and excluded from the release archive).
// Browser Firebase configuration is public. Never put service-account or Gemini API secrets here.
export const firebaseConfig = {
  apiKey: 'REPLACE_WITH_FIREBASE_WEB_API_KEY',
  authDomain: 'REPLACE_WITH_PROJECT.firebaseapp.com',
  projectId: 'REPLACE_WITH_PROJECT',
  appId: 'REPLACE_WITH_WEB_APP_ID'
};

// Local loopback development only. The SDK generates a token in the browser console.
// Register it privately in Firebase App Check. Never paste that token into a file.
export const localAppCheckDebug = true;
export const recaptchaEnterpriseSiteKey = 'REPLACE_WITH_PUBLIC_RECAPTCHA_ENTERPRISE_SITE_KEY';
export const cloudModel = 'gemini-3.5-flash-lite';
