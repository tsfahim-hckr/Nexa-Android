from pathlib import Path
import sys

project = Path(sys.argv[1])
path = project / "app/src/main/java/com/example/data/AuthManager.kt"
source = path.read_text()
old = """    val signInOption = GetSignInWithGoogleOption.Builder(serverClientId = clientId).build()
    val request = GetCredentialRequest.Builder()
        .addCredentialOption(signInOption)
        .build()

    scope.launch {
        try {
            val credential = credentialManager.getCredential(activity, request).credential
            if (credential is CustomCredential && credential.type == TYPE_GOOGLE_ID_TOKEN_CREDENTIAL) {
                val idToken = GoogleIdTokenCredential.createFrom(credential.data).idToken
                Firebase.auth.signInWithCredential(GoogleAuthProvider.getCredential(idToken, null))
                    .await()
                onAuthSuccess()
            } else {
                onAuthError("Unexpected credential type received.")
            }
        } catch (e: GetCredentialCancellationException) {
            Log.w("Auth", "Google Sign-In cancelled or dismissed: ${e.message}", e)
            onAuthCancelled()
        } catch (e: NoCredentialException) {
            Log.w("Auth", "No Google account found on device: ${e.message}", e)
            onAuthError("No Google account found on this device. Add a Google account in Settings to sign in.")
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            Log.e("Auth", "Google Sign-In failed", e)
            onAuthError(e.localizedMessage ?: "Sign in failed. Please try again.")
        }
    }
"""
new = """    val signInWithGoogleOption = GetSignInWithGoogleOption.Builder(serverClientId = clientId).build()
    val signInWithGoogleRequest = GetCredentialRequest.Builder()
        .addCredentialOption(signInWithGoogleOption)
        .build()

    // Compatibility fallback for Android/Google Play services versions where the dedicated
    // Sign in with Google credential flow does not return a usable credential.
    val accountPickerOption = GetGoogleIdOption.Builder()
        .setFilterByAuthorizedAccounts(false)
        .setServerClientId(clientId)
        .setAutoSelectEnabled(false)
        .build()
    val accountPickerRequest = GetCredentialRequest.Builder()
        .addCredentialOption(accountPickerOption)
        .build()

    scope.launch {
        try {
            val credential = try {
                credentialManager.getCredential(activity, signInWithGoogleRequest).credential
            } catch (e: GetCredentialCancellationException) {
                throw e
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                Log.w("Auth", "Primary Google credential flow unavailable; opening account picker", e)
                credentialManager.getCredential(activity, accountPickerRequest).credential
            }

            if (credential !is CustomCredential || credential.type != TYPE_GOOGLE_ID_TOKEN_CREDENTIAL) {
                onAuthError("Google did not return a valid sign-in credential. Please try again.")
                return@launch
            }

            val idToken = GoogleIdTokenCredential.createFrom(credential.data).idToken
            Firebase.auth.signInWithCredential(GoogleAuthProvider.getCredential(idToken, null)).await()
            onAuthSuccess()
        } catch (e: GetCredentialCancellationException) {
            Log.w("Auth", "Google Sign-In cancelled or dismissed: ${e.message}", e)
            onAuthCancelled()
        } catch (e: NoCredentialException) {
            Log.w("Auth", "No Google account credential available: ${e.message}", e)
            onAuthError("No Google account found. Add a Google account to this device and try again.")
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            Log.e("Auth", "Google Sign-In failed", e)
            onAuthError(e.localizedMessage ?: "Google sign-in failed. Check your internet connection and try again.")
        }
    }
"""
if old not in source:
    raise SystemExit("Expected Google sign-in block not found; refusing to modify unexpected source.")
path.write_text(source.replace(old, new))
print("Applied Google Sign-In compatibility fallback.")
