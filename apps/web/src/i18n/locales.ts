/**
 * Preparación i18n de la Fase 1 (PROJECT_SPEC.md §6.2, §14, P-11).
 * Sin librería externa todavía: diccionarios por locale con fallback a español.
 * Las traducciones del resto de idiomas objetivo (§7) se añaden progresivamente.
 */
export const locales = {
  es: {
    title: "THE WORLD'S PET",
    subtitle: "Una mascota para todo el mundo, construida por la comunidad.",
    placeholderNote: "Vista 2D de respaldo de Meli (la escena 3D está cargando o no está disponible).",
    backend: "Backend",
    database: "Base de datos",
    aiProvider: "Proveedor de IA",
    loading: "Conectando con el backend…",
    error: "No se pudo contactar con el backend. Revisa que la API esté en marcha (ver README).",
    personality: "Personalidad (semilla provisional)",
    mood: "Estado",
    energy: "Energía",
    curiosity: "Curiosidad",
    sociability: "Sociabilidad",
    humor: "Humor",
    courage: "Valentía",
    affection: "Afectividad",
    patience: "Paciencia",
    ok: "OK",
    errorShort: "Error",
    teachTitle: "Enséñale algo",
    teachHint: "La mascota guarda lo aprendido en su memoria colectiva, para todas las personas.",
    teachPlaceholder: "Hoy te voy a enseñar: los pulpos tienen tres corazones",
    teachButton: "Enseñar",
    askTitle: "Pregúntale",
    askPlaceholder: "¿Cuántos corazones tiene un pulpo?",
    askButton: "Preguntar",
    language: "Idioma",
    uiLanguage: "Idioma de la pantalla",
    contentLanguage: "Idioma del mensaje",
    contentLanguageHint:
      "El idioma del mensaje (enseñar o preguntar) puede ser distinto del idioma de la pantalla.",
    sending: "Pensando…",
    composerHint:
      "Habla con Meli con tus palabras: pregúntale algo o enséñale lo que sabes. Si no lo recuerda, te lo dirá.",
    composerPlaceholder:
      "Escríbele a Meli… p. ej. «Los pulpos tienen tres corazones» o «¿Cuántos corazones tiene un pulpo?»",
    aiDisclosure:
      "Meli es una inteligencia artificial, no una persona ni un profesional. Aprende de lo que le enseñas y puede equivocarse.",
    trialIntro:
      "Puedes probar a Meli con un par de preguntas sin cuenta. Para enseñarle y que recuerde necesitas iniciar sesión.",
    trialLimitReached:
      "Has agotado las preguntas de prueba. Inicia sesión para seguir hablando con Meli y que te recuerde.",
    sendButton: "Enviar",
    voiceHoldToTalk: "Mantener para hablar",
    voiceRecording: "Escuchando… suelta para transcribir",
    voiceTranscribing: "Transcribiendo tu voz…",
    voiceBusy: "Meli está escuchando a otra persona ahora mismo. Inténtalo en unos segundos.",
    voiceUnavailable: "La voz no está disponible ahora mismo; puedes escribirle.",
    voiceUnsupported: "La voz solo está instalada en español e inglés.",
    voiceDenied: "No diste permiso para usar el micrófono.",
    voiceNoMicrophone: "Este navegador no tiene micrófono disponible.",
    voiceTooLong: "Audio demasiado largo (máximo 30 segundos).",
    voiceEmpty: "No se entendió nada; inténtalo de nuevo más cerca del micrófono.",
    voiceOutputEnable: "Activar voz de salida",
    voiceOutputDisable: "Silenciar voz de salida",
    voiceOutputOnLabel: "Voz de salida activada",
    voiceOutputOffLabel: "Voz de salida desactivada",
    voiceReplay: "Reescuchar",
    voiceLabLabel: "Voz (lab)",
    voiceLabTest: "Probar voz",
    networkError: "No pude completar la operación. Revisa tu conexión e inténtalo de nuevo.",
    timeoutError: "La mascota está tardando demasiado en pensar. Inténtalo de nuevo en unos segundos.",
    petSays: "La mascota dice",
    outcomeAccepted: "Aprendido",
    outcomeDuplicate: "Ya lo sabía",
    outcomeDisputed: "En disputa",
    outcomePending: "Pendiente de revisión",
    outcomeRejected: "No incorporado",
    sharedPet: "Una única mascota para todo el mundo",
    sharedPetHint: "La misma criatura y la misma memoria para todas las personas, en todos los idiomas.",
    conversation: "Conversación",
    transcriptEmpty: "Saluda a la mascota o enséñale algo nuevo.",
    suggestionsLabel: "Ideas para empezar",
    suggestionAsk: "¿Cuántos corazones tiene un pulpo?",
    suggestionTeach: "Los pulpos tienen tres corazones",
    modeAsk: "Preguntar",
    modeTeach: "Enseñar",
    statusKnown: "Lo recuerda",
    statusUnknown: "Todavía no lo sabe",
    statusAmbiguous: "Necesita aclaración",
    statusRejected: "No puedo responder eso",
    moodNeutral: "tranquila",
    moodHappy: "alegre",
    moodCurious: "curiosa",
    moodSleepy: "somnolienta",
    moodSad: "triste",
    sleepRestingTitle: "Estoy descansando…",
    sleepRestingBody: "pero siempre aquí para ti",
    login: "Iniciar sesión",
    register: "Crear cuenta",
    logout: "Cerrar sesión",
    account: "Tu cuenta",
    accountLoginRequired: "Inicia sesión para gestionar tu cuenta.",
    accountCheckingSession: "Comprobando tu sesión…",
    emailLabel: "Correo electrónico",
    passwordLabel: "Contraseña",
    showPassword: "Mostrar",
    hidePassword: "Ocultar",
    currentPasswordLabel: "Contraseña actual",
    newPasswordLabel: "Nueva contraseña",
    confirmPasswordLabel: "Repite la nueva contraseña",
    loginButton: "Entrar",
    registerButton: "Crear cuenta",
    forgotPassword: "¿Olvidaste tu contraseña?",
    checkEmailTitle: "Revisa tu correo",
    checkEmailBody:
      "Te hemos enviado un enlace de verificación. Ábrelo para activar tu cuenta; si no lo ves, revisa también el spam.",
    verifyEmailTitle: "Verifica tu correo",
    verifyEmailBody:
      "Confirma tu dirección para terminar de activar tu cuenta. El enlace es de un solo uso.",
    verifyEmailButton: "Confirmar verificación",
    verifyEmailSuccess: "Tu correo está verificado. Ya puedes iniciar sesión.",
    verifyEmailError: "Este enlace no es válido o ha caducado. Pide uno nuevo.",
    tokenMissing:
      "Este enlace no incluye un código válido (puede que esté incompleto o haya caducado). Abre el enlace completo del correo o pide uno nuevo.",
    resendVerification: "Reenviar verificación",
    resendSent: "Si la cuenta existe y aún no está verificada, te enviamos un nuevo correo.",
    emailNotVerified:
      "Tu correo aún no está verificado. Puedes seguir explorando; verifica tu dirección para completar tu cuenta.",
    resetRequestTitle: "Recuperar contraseña",
    resetRequestBody: "Escribe tu correo y te enviaremos un enlace para elegir una nueva contraseña.",
    resetRequestButton: "Enviar enlace",
    resetRequestSent: "Si la cuenta existe, recibirás un correo con el enlace.",
    resetPasswordTitle: "Elige una nueva contraseña",
    resetPasswordButton: "Guardar nueva contraseña",
    resetPasswordSuccess: "Tu contraseña se ha actualizado. Inicia sesión con la nueva.",
    tokenInvalid: "Este enlace no es válido o ha caducado. Solicita uno nuevo.",
    profileVerified: "Correo verificado",
    profileNotVerified: "Correo sin verificar",
    changePasswordTitle: "Cambiar contraseña",
    changePasswordButton: "Cambiar contraseña",
    changePasswordSuccess: "Contraseña actualizada.",
    wrongCurrentPassword: "La contraseña actual no es correcta.",
    privateMemoriesTitle: "Lo que Meli recuerda de ti",
    privateMemoriesHint:
      "Solo tú puedes verlo. Puedes borrar cualquier recuerdo cuando quieras.",
    privateMemoriesEmpty: "Todavía no recuerdo nada tuyo.",
    memoryUserName: "Tu nombre",
    memoryUserPetName: "Nombre de tu mascota",
    memoryUserPetBreed: "Raza de tu mascota",
    memoryUserLike: "Te gusta",
    deleteMemory: "Borrar",
    deleteAccountTitle: "Eliminar cuenta",
    deleteAccountWarning:
      "Se borrarán tu cuenta, tus conversaciones y los recuerdos privados de Meli sobre ti. Los conocimientos ya aceptados en la memoria colectiva permanecerán, sin tu nombre.",
    deleteAccountButton: "Eliminar mi cuenta",
    initiativeLabel: "Iniciativa de Meli",
    initiativeHint:
      "Con qué frecuencia Meli puede hacerte una pregunta cuando le falta un dato.",
    initiativeDiscreet: "Discreta",
    initiativeBalanced: "Equilibrada",
    initiativeChatty: "Preguntona",
    careLabel: "Cuidar a Meli",
    careFeed: "Alimentar",
    carePet: "Acariciar",
    carePlay: "Jugar",
    careHint: "Cuidarla cambia su energía, su ánimo y su afectividad.",
    authGenericError: "No hemos podido completar la operación. Inténtalo de nuevo.",
    invalidCredentials: "Credenciales no válidas.",
    passwordPolicyHint:
      "La contraseña debe tener al menos 10 caracteres, no ser demasiado común ni todo números.",
    passwordsDoNotMatch: "Las contraseñas no coinciden.",
    tooManyAttempts: "Demasiados intentos. Espera un rato e inténtalo de nuevo.",
    conversations: "Tus conversaciones",
    newConversation: "Nueva conversación",
    deleteConversation: "Eliminar conversación",
    archiveConversation: "Archivar conversación",
    editTitle: "Título",
    deleteConversationWarning:
      "Se eliminará tu historial privado de esta conversación. Los conocimientos que ya se hayan aceptado permanecerán en la memoria colectiva de la mascota.",
    privateHistoryNotice:
      "Tus conversaciones son privadas. Las enseñanzas aceptadas pueden incorporarse a la memoria compartida de la mascota.",
    loginRequired: "Inicia sesión para hablar con la mascota.",
    teachRequiresVerified: "Verifica tu correo para poder enseñar.",
    loadOlderMessages: "Cargar mensajes anteriores",
    retryInline: "Reintentar",
    meliThinking: "Meli está pensando…",
    replyFailed: "No pude responder ahora mismo.",
    noConversations: "Aún no tienes conversaciones.",
    untitledConversation: "Sin título",
    backHome: "Volver a la mascota",
    haveAccount: "¿Ya tienes cuenta? Inicia sesión",
    noAccount: "¿Aún no tienes cuenta? Créala",
    pet3dLoading: "Cargando la mascota 3D…",
    pet3dError: "No se pudo cargar la mascota 3D; se muestra la versión provisional.",
    petGreetingTitle: "¡Hola!",
    petGreetingBody: "Soy {name} y juntos vamos a descubrir un mundo increíble.",
    greetingDawn: "¡Buenos días!",
    greetingDay: "¡Hola!",
    greetingDusk: "¡Buenas tardes!",
    greetingNight: "¡Buenas noches!",
    wishStarLabel: "Estrella fugaz de Meli",
    wishStarNote: "¡Meli ha visto una estrella fugaz! Pide un deseo.",
    soundMute: "Silenciar el sonido del mundo",
    soundUnmute: "Activar el sonido del mundo",
    soundOnLabel: "Sonido del mundo activado",
    soundOffLabel: "Sonido del mundo silenciado",
    constellationLabel: "Cielo de la memoria de Meli",
    howItWorks: "¿Cómo funciona?",
    howItWorksBody:
      "Pregúntale lo que quieras o enséñale algo nuevo: lo que aprende queda en su memoria colectiva para todas las personas. Puedes preguntar sin saberlo todo: si no lo recuerda, te lo dirá con sinceridad.",
    supportNav: "Apoyar a Meli",
    supportTitle: "Ayuda a mantener viva a Meli",
    supportIntro:
      "Meli es una sola mascota para todo el mundo. Puedes usarla gratis y, si quieres, apoyar los costes de servidor, IA y correo que la mantienen despierta.",
    supportFreeMemory:
      "La memoria colectiva de Meli siempre será gratuita: lo que aprende una persona puede descubrirlo cualquier otra, en cualquier idioma.",
    supportWhatIsTitle: "¿Qué estás apoyando?",
    supportWhatIsMeli:
      "Meli es una única mascota digital compartida por todo el mundo: no hay una mascota por persona.",
    supportWhatIsLearn:
      "Aprende de la comunidad y guarda una memoria colectiva. Lo que le enseña una persona, puede responderlo a otra en otro idioma.",
    supportWhatIsCosts:
      "Tu apoyo ayuda a pagar el servidor, la IA, el correo, las copias de seguridad y la voz local que la mantienen despierta.",
    supportAvatarAlt: "Meli, la mascota del mundo",
    supportFreeTitle: "Gratuito",
    supportFreeBadge: "Para empezar",
    supportFreeDesc: "Descubre a Meli, cuídala y enséñale cosas con todas las personas.",
    supportFreeFeatureDiary: "Memoria colectiva y diario público de Meli",
    supportFreeFeatureCare: "Cuidados sin coste de IA: alimentar, acariciar y jugar",
    supportFreeFeatureTalk: "Conversación con una cuota gratuita limitada",
    supportFreeFeatureTeach: "Enseñar con verificación de correo y límites contra el abuso",
    supportFreeCta: "Hablar con Meli",
    supportPatronTitle: "Mecenas",
    supportPatronBadge: "Donación voluntaria",
    supportPatronDesc: "Financia el bien común sin comprar ventajas ni influencia.",
    supportPatronFeatureRecognition: "Reconocimiento como mecenas si lo deseas",
    supportPatronFeatureGifts: "Regalos globales para Meli que disfruta toda la comunidad",
    supportPatronFeatureCosts: "Ayuda a pagar servidor, IA, correo y backups",
    supportFriendTitle: "Amigo",
    supportFriendBadge: "Suscripción",
    supportFriendDesc: "Para quien quiere pasar más tiempo con Meli y usarla más.",
    supportFriendFeatureMoreUse: "Mayor cuota de conversación con IA",
    supportFriendFeatureVoice: "Mayor cuota de voz autogestionada",
    supportFriendFeaturePriority: "Mejores modelos verificados y prioridad razonable",
    supportFriendFeaturePrivateMemory: "Historial y memoria privada ampliados",
    supportComingSoon: "Próximamente",
    supportComingSoonHint:
      "Todavía no aceptamos pagos. Los precios y condiciones definitivas se publicarán cuando estén medidos y revisados.",
    supportNeverTitle: "Qué nunca se vende",
    supportNeverMemory: "La memoria colectiva ni el diario público de Meli.",
    supportNeverInfluence: "Influencia sobre hechos, moderación o personalidad: cada cuenta cuenta como una sola fuente.",
    supportNeverPrivacy: "Tu privacidad: ver, exportar y borrar tus datos no depende de ningún plan.",
    supportFaqTitle: "Preguntas frecuentes",
    supportFaqFreeQ: "¿Meli dejará de ser gratis?",
    supportFaqInfluenceQ: "¿Pagar me da más influencia sobre lo que aprende?",
    supportFaqWhenQ: "¿Cuándo se podrá pagar?",
    supportFaqFree:
      "Puedes seguir usando a Meli gratis. Los planes de apoyo solo añaden capacidad o financian el funcionamiento; nunca cierran la memoria colectiva.",
    supportFaqInfluence:
      "No. Pagar no hace que una enseñanza pese más ni que Meli crea algo sin validación. El backend decide igual para todas las cuentas.",
    supportFaqTransparency:
      "Los precios definitivos se fijarán midiendo el coste real por usuario y se publicarán con su revisión legal. Esta página es informativa: aún no hay checkout.",
  },
  en: {
    title: "THE WORLD'S PET",
    subtitle: "One pet for the whole world, built by the community.",
    placeholderNote: "Meli's 2D fallback view (the 3D scene is loading or unavailable).",
    backend: "Backend",
    database: "Database",
    aiProvider: "AI provider",
    loading: "Connecting to the backend…",
    error: "Could not reach the backend. Check the API is running (see README).",
    personality: "Personality (provisional seed)",
    mood: "Mood",
    energy: "Energy",
    curiosity: "Curiosity",
    sociability: "Sociability",
    humor: "Humor",
    courage: "Courage",
    affection: "Affection",
    patience: "Patience",
    ok: "OK",
    errorShort: "Error",
    teachTitle: "Teach it something",
    teachHint: "The pet stores what it learns in its shared memory, for everyone.",
    teachPlaceholder: "Today I will teach you: octopuses have three hearts",
    teachButton: "Teach",
    askTitle: "Ask it",
    askPlaceholder: "How many hearts does an octopus have?",
    askButton: "Ask",
    language: "Language",
    uiLanguage: "Screen language",
    contentLanguage: "Message language",
    contentLanguageHint:
      "The language of your message (teaching or asking) may differ from the screen language.",
    sending: "Thinking…",
    composerHint:
      "Talk to Meli in your own words: ask something or teach what you know. If it doesn't remember, it will tell you.",
    composerPlaceholder:
      "Write to Meli… e.g. “Octopuses have three hearts” or “How many hearts does an octopus have?”",
    aiDisclosure:
      "Meli is an artificial intelligence, not a person or a professional. She learns from what you teach her and can be wrong.",
    trialIntro:
      "You can try Meli with a couple of questions without an account. To teach her and have her remember, you need to log in.",
    trialLimitReached:
      "You have used up the trial questions. Log in to keep talking with Meli and have her remember you.",
    sendButton: "Send",
    voiceHoldToTalk: "Hold to talk",
    voiceRecording: "Listening… release to transcribe",
    voiceTranscribing: "Transcribing your voice…",
    voiceBusy: "Meli is listening to someone else right now. Please try again in a few seconds.",
    voiceUnavailable: "Voice is not available right now; you can write to her instead.",
    voiceUnsupported: "Voice is only available in Spanish and English.",
    voiceDenied: "Microphone permission was not granted.",
    voiceNoMicrophone: "This browser has no microphone available.",
    voiceTooLong: "Audio is too long (30 seconds maximum).",
    voiceEmpty: "Nothing was understood; please try again closer to the microphone.",
    voiceOutputEnable: "Enable voice output",
    voiceOutputDisable: "Mute voice output",
    voiceOutputOnLabel: "Voice output on",
    voiceOutputOffLabel: "Voice output off",
    voiceReplay: "Listen again",
    voiceLabLabel: "Voice (lab)",
    voiceLabTest: "Test voice",
    networkError: "I could not complete that. Check your connection and try again.",
    timeoutError: "The pet is taking too long to think. Please try again in a few seconds.",
    petSays: "The pet says",
    outcomeAccepted: "Learned",
    outcomeDuplicate: "Already knew it",
    outcomeDisputed: "Disputed",
    outcomePending: "Pending review",
    outcomeRejected: "Not added",
    sharedPet: "One single pet for the whole world",
    sharedPetHint: "The same creature and the same memory for everyone, in every language.",
    conversation: "Conversation",
    transcriptEmpty: "Say hello to the pet or teach it something new.",
    suggestionsLabel: "Ideas to get started",
    suggestionAsk: "How many hearts does an octopus have?",
    suggestionTeach: "Octopuses have three hearts",
    modeAsk: "Ask",
    modeTeach: "Teach",
    statusKnown: "It remembers",
    statusUnknown: "It does not know yet",
    statusAmbiguous: "Needs clarification",
    statusRejected: "I can't answer that",
    moodNeutral: "calm",
    moodHappy: "happy",
    moodCurious: "curious",
    moodSleepy: "sleepy",
    moodSad: "sad",
    sleepRestingTitle: "I'm resting…",
    sleepRestingBody: "but I'm always here for you",
    login: "Log in",
    register: "Create account",
    logout: "Log out",
    account: "Your account",
    accountLoginRequired: "Log in to manage your account.",
    accountCheckingSession: "Checking your session…",
    emailLabel: "Email address",
    passwordLabel: "Password",
    showPassword: "Show",
    hidePassword: "Hide",
    currentPasswordLabel: "Current password",
    newPasswordLabel: "New password",
    confirmPasswordLabel: "Repeat the new password",
    loginButton: "Log in",
    registerButton: "Create account",
    forgotPassword: "Forgot your password?",
    checkEmailTitle: "Check your email",
    checkEmailBody:
      "We sent you a verification link. Open it to activate your account; if you don't see it, check your spam folder too.",
    verifyEmailTitle: "Verify your email",
    verifyEmailBody:
      "Confirm your address to finish activating your account. The link is single-use.",
    verifyEmailButton: "Confirm verification",
    verifyEmailSuccess: "Your email is verified. You can now log in.",
    verifyEmailError: "This link is not valid or has expired. Request a new one.",
    tokenMissing:
      "This link does not include a valid code (it may be incomplete or expired). Open the full link from the email or request a new one.",
    resendVerification: "Resend verification",
    resendSent: "If the account exists and is not yet verified, we sent you a new email.",
    emailNotVerified:
      "Your email is not verified yet. You can keep exploring; verify your address to complete your account.",
    resetRequestTitle: "Recover your password",
    resetRequestBody: "Enter your email and we will send you a link to choose a new password.",
    resetRequestButton: "Send link",
    resetRequestSent: "If the account exists, you will receive an email with the link.",
    resetPasswordTitle: "Choose a new password",
    resetPasswordButton: "Save new password",
    resetPasswordSuccess: "Your password has been updated. Log in with the new one.",
    tokenInvalid: "This link is not valid or has expired. Request a new one.",
    profileVerified: "Email verified",
    profileNotVerified: "Email not verified",
    changePasswordTitle: "Change password",
    changePasswordButton: "Change password",
    changePasswordSuccess: "Password updated.",
    wrongCurrentPassword: "The current password is incorrect.",
    privateMemoriesTitle: "What Meli remembers about you",
    privateMemoriesHint:
      "Only you can see this. You can delete any memory whenever you like.",
    privateMemoriesEmpty: "I don't remember anything about you yet.",
    memoryUserName: "Your name",
    memoryUserPetName: "Your pet's name",
    memoryUserPetBreed: "Your pet's breed",
    memoryUserLike: "You like",
    deleteMemory: "Delete",
    deleteAccountTitle: "Delete account",
    deleteAccountWarning:
      "Your account, your conversations and Meli's private memories about you will be deleted. Knowledge already accepted in the collective memory will remain, without your name.",
    deleteAccountButton: "Delete my account",
    initiativeLabel: "Meli's initiative",
    initiativeHint:
      "How often Meli may ask you a question when it is missing a detail.",
    initiativeDiscreet: "Discreet",
    initiativeBalanced: "Balanced",
    initiativeChatty: "Chatty",
    careLabel: "Care for Meli",
    careFeed: "Feed",
    carePet: "Pet",
    carePlay: "Play",
    careHint: "Caring for her changes her energy, mood and affection.",
    authGenericError: "We could not complete that. Please try again.",
    invalidCredentials: "Invalid credentials.",
    passwordPolicyHint:
      "The password must be at least 10 characters long, not too common, and not all numbers.",
    passwordsDoNotMatch: "Passwords do not match.",
    tooManyAttempts: "Too many attempts. Wait a while and try again.",
    conversations: "Your conversations",
    newConversation: "New conversation",
    deleteConversation: "Delete conversation",
    archiveConversation: "Archive conversation",
    editTitle: "Title",
    deleteConversationWarning:
      "Your private history for this conversation will be deleted. Knowledge that was already accepted will remain in the pet's collective memory.",
    privateHistoryNotice:
      "Your conversations are private. Accepted teachings may become part of the pet's shared memory.",
    loginRequired: "Log in to talk to the pet.",
    teachRequiresVerified: "Verify your email to be able to teach.",
    loadOlderMessages: "Load older messages",
    retryInline: "Try again",
    meliThinking: "Meli is thinking…",
    replyFailed: "I couldn't reply just now.",
    noConversations: "You don't have any conversations yet.",
    untitledConversation: "Untitled",
    backHome: "Back to the pet",
    haveAccount: "Already have an account? Log in",
    noAccount: "Don't have an account yet? Create one",
    pet3dLoading: "Loading the 3D pet…",
    pet3dError: "The 3D pet could not be loaded; showing the provisional version.",
    petGreetingTitle: "Hello!",
    petGreetingBody: "I'm {name} and together we'll discover an amazing world.",
    greetingDawn: "Good morning!",
    greetingDay: "Hello!",
    greetingDusk: "Good evening!",
    greetingNight: "Good night!",
    wishStarLabel: "Meli's shooting star",
    wishStarNote: "Meli saw a shooting star! Make a wish.",
    soundMute: "Mute the world sound",
    soundUnmute: "Enable the world sound",
    soundOnLabel: "World sound on",
    soundOffLabel: "World sound muted",
    constellationLabel: "Meli's memory sky",
    howItWorks: "How does it work?",
    howItWorksBody:
      "Ask it anything or teach it something new: what it learns stays in its shared memory for everyone. It will honestly tell you when it doesn't know something yet.",
    supportNav: "Support Meli",
    supportTitle: "Help keep Meli alive",
    supportIntro:
      "Meli is one single pet for the whole world. You can use her for free and, if you wish, chip in for the server, AI and email costs that keep her awake.",
    supportFreeMemory:
      "Meli's collective memory will always be free: what one person teaches her, anyone else can discover in any language.",
    supportWhatIsTitle: "What are you supporting?",
    supportWhatIsMeli:
      "Meli is one single digital pet shared by the whole world: there is no pet per person.",
    supportWhatIsLearn:
      "She learns from the community and keeps a collective memory. What one person teaches her, she can answer to someone else in another language.",
    supportWhatIsCosts:
      "Your support helps pay for the server, AI, email, backups and local voice that keep her awake.",
    supportAvatarAlt: "Meli, the world's pet",
    supportFreeTitle: "Free",
    supportFreeBadge: "To get started",
    supportFreeDesc: "Discover Meli, care for her and teach her things together with everyone.",
    supportFreeFeatureDiary: "Meli's collective memory and public diary",
    supportFreeFeatureCare: "Zero-AI care: feeding, petting and playing",
    supportFreeFeatureTalk: "Conversation within a limited free allowance",
    supportFreeFeatureTeach: "Teaching with email verification and anti-abuse limits",
    supportFreeCta: "Talk to Meli",
    supportPatronTitle: "Patron",
    supportPatronBadge: "Voluntary donation",
    supportPatronDesc: "Fund the common good without buying advantages or influence.",
    supportPatronFeatureRecognition: "Recognition as a patron, if you want it",
    supportPatronFeatureGifts: "Global gifts for Meli that the whole community enjoys",
    supportPatronFeatureCosts: "Helps pay for the server, AI, email and backups",
    supportFriendTitle: "Friend",
    supportFriendBadge: "Subscription",
    supportFriendDesc: "For those who want to spend more time with Meli and use her more.",
    supportFriendFeatureMoreUse: "A larger AI conversation allowance",
    supportFriendFeatureVoice: "A larger self-managed voice allowance",
    supportFriendFeaturePriority: "Better verified models and fair priority",
    supportFriendFeaturePrivateMemory: "Extended history and private memory",
    supportComingSoon: "Coming soon",
    supportComingSoonHint:
      "We are not taking payments yet. Final prices and terms will be published once they are measured and reviewed.",
    supportNeverTitle: "What is never for sale",
    supportNeverMemory: "Meli's collective memory or public diary.",
    supportNeverInfluence: "Influence over facts, moderation or personality: every account counts as a single source.",
    supportNeverPrivacy: "Your privacy: viewing, exporting and deleting your data never depends on a plan.",
    supportFaqTitle: "Frequently asked questions",
    supportFaqFreeQ: "Will Meli stop being free?",
    supportFaqInfluenceQ: "Does paying give me more influence over what she learns?",
    supportFaqWhenQ: "When will payments open?",
    supportFaqFree:
      "You can keep using Meli for free. Support plans only add capacity or fund operations; they never lock the collective memory.",
    supportFaqInfluence:
      "No. Paying does not make a teaching weigh more, nor make Meli believe something without validation. The backend decides the same way for every account.",
    supportFaqTransparency:
      "Final prices will be set by measuring the real cost per user and published with legal review. This page is informational: there is no checkout yet.",
  },
} as const;

/** Estructura de un catálogo: mismas claves que `en`, valores string. */
export type LocaleStrings = {
  readonly [K in keyof (typeof locales)["en"]]: string;
};
export type Locale = keyof typeof locales;

/** Locales de interfaz con catálogo completo hoy (Sprint 3: solo es/en). */
export const SUPPORTED_UI_LANGUAGES = ["es", "en"] as const;
export type UiLocale = (typeof SUPPORTED_UI_LANGUAGES)[number];

/** Idiomas de contenido validados hoy (moderación + plantillas + recuperación). */
export const SUPPORTED_CONTENT_LANGUAGES = ["es", "en"] as const;
export type ContentLanguage = (typeof SUPPORTED_CONTENT_LANGUAGES)[number];

/**
 * Los 14 tags objetivo de la arquitectura (13 lenguas, chino ×2). Estar aquí
 * NO declara un idioma soportado: cada lista de arriba crece solo cuando su
 * ola pasa los criterios de calidad (PROJECT_SPEC §16 para conocimiento).
 */
export const TARGET_LANGUAGES = [
  "en",
  "zh-Hans",
  "zh-Hant",
  "es",
  "hi",
  "ar",
  "fr",
  "bn",
  "pt",
  "ru",
  "ur",
  "id",
  "de",
  "ja",
] as const;
export type TargetLanguage = (typeof TARGET_LANGUAGES)[number];

/** Nombres propios de cada idioma para los selectores, en cualquier UI. */
export const LANGUAGE_NAMES: Record<TargetLanguage, string> = {
  en: "English",
  "zh-Hans": "简体中文",
  "zh-Hant": "繁體中文",
  es: "Español",
  hi: "हिन्दी",
  ar: "العربية",
  fr: "Français",
  bn: "বাংলা",
  pt: "Português",
  ru: "Русский",
  ur: "اردو",
  id: "Bahasa Indonesia",
  de: "Deutsch",
  ja: "日本語",
};

const RTL_PRIMARY_SUBTAGS = new Set(["ar", "ur"]);

export function isRtlLanguage(tag: string): boolean {
  return RTL_PRIMARY_SUBTAGS.has(tag.toLowerCase().replace("_", "-").split("-")[0]);
}

export function directionForLanguage(tag: string): "rtl" | "ltr" {
  return isRtlLanguage(tag) ? "rtl" : "ltr";
}

/**
 * Coincidencia de una preferencia con la lista de soportados: exacta →
 * chino por script/región → mismo subtag primario. Devuelve la grafía
 * canónica de la lista o undefined.
 */
export function matchSupportedLanguage(
  candidate: string | null | undefined,
  supported: readonly string[] = SUPPORTED_UI_LANGUAGES,
): string | undefined {
  if (!candidate) return undefined;
  const wanted = candidate.trim().replace(/_/g, "-").toLowerCase();
  if (!wanted) return undefined;
  const exact = supported.find((s) => s.toLowerCase() === wanted);
  if (exact) return exact;

  const parts = wanted.split("-");
  if (parts[0] === "zh") {
    const script = parts.find((p) => p === "hans" || p === "hant");
    const region = parts.find((p) => /^[a-z]{2}$/.test(p) && p !== "zh");
    const desiredScript =
      script ?? (region && ["tw", "hk", "mo"].includes(region) ? "hant" : "hans");
    const chinese = supported.find(
      (s) => s.toLowerCase() === `zh-${desiredScript}`,
    );
    if (chinese) return chinese;
  }
  return supported.find((s) => s.toLowerCase().split("-")[0] === parts[0]);
}

export interface UiLocaleResolution {
  profileLanguage?: string | null;
  manualLanguage?: string | null;
  browserLanguages?: readonly string[];
}

/**
 * Precedencia de idioma de interfaz (Sprint 3), sin efectos colaterales:
 * perfil > elección manual del navegador > preferencias del navegador
 * (en orden) > inglés. La persistencia/promoción a perfil la hace App.
 */
export function resolveUiLocale(
  input: UiLocaleResolution,
  supported: readonly string[] = SUPPORTED_UI_LANGUAGES,
): UiLocale {
  const fromProfile = matchSupportedLanguage(input.profileLanguage, supported);
  if (fromProfile) return fromProfile as UiLocale;
  const fromManual = matchSupportedLanguage(input.manualLanguage, supported);
  if (fromManual) return fromManual as UiLocale;
  for (const candidate of input.browserLanguages ?? []) {
    const matched = matchSupportedLanguage(candidate, supported);
    if (matched) return matched as UiLocale;
  }
  const english = supported.find((s) => s.toLowerCase() === "en");
  return (english ?? supported[0]) as UiLocale;
}

export function interpolate(
  template: string,
  vars?: Record<string, string | number>,
): string {
  if (!vars) return template;
  return template.replace(/\{(\w+)\}/g, (whole, name: string) =>
    name in vars ? String(vars[name]) : whole,
  );
}

/** t() propia y tipada (sin i18next todavía): fallback a inglés por clave. */
export function translate(
  locale: UiLocale,
  key: keyof LocaleStrings,
  vars?: Record<string, string | number>,
): string {
  const template = locales[locale][key] ?? locales.en[key];
  return interpolate(template, vars);
}

/** Categoría plural CLDR para un locale (p. ej. ru: few/many; ar: hasta 6). */
export function pluralCategory(locale: string, count: number): string {
  return new Intl.PluralRules(locale).select(count);
}

/**
 * Claves de plural por convención: `"<base>_<categoría>"` con respaldo a
 * `"<base>_other"` y después a inglés. Sin claves así en los catálogos
 * actuales; preparada para las oleadas que las necesiten.
 */
export function translatePlural(
  locale: UiLocale,
  baseKey: string,
  count: number,
  vars?: Record<string, string | number>,
): string {
  const category = pluralCategory(locale, count);
  const catalog = locales[locale] as Record<string, string>;
  const english = locales.en as Record<string, string>;
  const template =
    catalog[`${baseKey}_${category}`] ??
    catalog[`${baseKey}_other`] ??
    english[`${baseKey}_${category}`] ??
    english[`${baseKey}_other`] ??
    baseKey;
  return interpolate(template, { count, ...vars });
}

// --- Persistencia en el navegador (solo se escribe en manual anónimo) ------

export const MANUAL_UI_LANGUAGE_KEY = "worldpet.ui-locale.manual";
export const CONTENT_LANGUAGE_KEY = "worldpet.content-language";

function storageGet(key: string): string | null {
  try {
    return typeof window === "undefined"
      ? null
      : window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

function storageSet(key: string, value: string): void {
  try {
    if (typeof window !== "undefined") window.localStorage.setItem(key, value);
  } catch {
    // Sin almacenamiento (modo privado estricto, SSR): la sesión sigue con
    // la detección; no se rompe la app.
  }
}

export function readManualUiLanguage(): string | null {
  return storageGet(MANUAL_UI_LANGUAGE_KEY);
}

export function writeManualUiLanguage(value: string): void {
  storageSet(MANUAL_UI_LANGUAGE_KEY, value);
}

export function readContentLanguage(): string | null {
  return storageGet(CONTENT_LANGUAGE_KEY);
}

export function writeContentLanguage(value: string): void {
  storageSet(CONTENT_LANGUAGE_KEY, value);
}

export function detectBrowserLanguages(): string[] {
  if (typeof navigator === "undefined") return [];
  const languages = navigator.languages?.length
    ? navigator.languages
    : [navigator.language];
  return Array.from(languages).filter(Boolean);
}

/** Resolución anónima por defecto (sin perfil): manual > navegador > inglés. */
export function detectLocale(): UiLocale {
  return resolveUiLocale({
    manualLanguage: readManualUiLanguage(),
    browserLanguages: detectBrowserLanguages(),
  });
}
