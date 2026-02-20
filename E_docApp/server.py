import uuid
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, Request, UploadFile, File
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import pyodbc
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
import smtplib
from email.message import EmailMessage
import io
from datetime import datetime
import bcrypt
from jose import jwt, JWTError
from fastapi import Header, HTTPException
from datetime import timedelta
import os
import bcrypt
from typing import Optional
from datetime import datetime
import base64
import hashlib
import time, hashlib

# =========================
# JWT - token utilisateur
# =========================

SECRET_KEY = "SUPER_SECRET_KEY_123"
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 60

def create_token(id_user: int):
    payload = {
        "id_user": id_user,
        "exp": datetime.utcnow() + timedelta(minutes=TOKEN_EXPIRE_MINUTES)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def get_id_user_from_token(authorization: str):
    if not authorization:
        raise HTTPException(status_code=401, detail="Token manquant")

    try:
        token = authorization.split(" ")[1]  # Bearer TOKEN
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload["id_user"]
    except (JWTError, IndexError):
        raise HTTPException(status_code=401, detail="Token invalide ou expiré")


app = FastAPI()

# =========================
# Middleware CORS
# =========================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Servir les fichiers statiques
# ------------------------
# chemin absolu vers le dossier uploads
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "static", "uploads")

# crée le dossier s'il n'existe pas (optionnel)
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

# on monte le dossier pour qu'il soit accessible via /uploads
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

# =========================
# CONFIG SQL SERVER
# =========================
server = 'localhost'
database = 'Edoc_db'
username = 'talend_user'
password = '1234'
driver = 'ODBC Driver 17 for SQL Server'

def get_connection():
    return pyodbc.connect(
        f'DRIVER={driver};SERVER={server};DATABASE={database};UID={username};PWD={password}'
    )



    

# =========================
# FONCTIONS PDF (naissance & mariage)
# =========================
def generate_pdf_naissance(nom, prenom, date_naissance, lieu_naissance,
                           nationalite, sexe, nom_pere, nom_mere):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=(595, 842))
    width, height = 595, 842
    # ... code identique à server 1 ...
    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.read()

def generate_pdf_mariage(
    nom_femme, profession_femme, date_naissance_femme, lieu_naissance_femme, pere_femme, mere_femme,
    nom_homme, profession_homme, date_naissance_homme, lieu_naissance_homme, pere_homme, mere_homme,
    ville_mariage="Ville de XXXXX", montant_dot="Dirham (1 MAD)"
):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2*cm)

    styles = getSampleStyleSheet()
    style_center = ParagraphStyle(
        name="Center", parent=styles["Normal"], alignment=TA_CENTER, fontSize=14, spaceAfter=12
    )
    style_justify = ParagraphStyle(
        name="Justify", parent=styles["Normal"], alignment=TA_JUSTIFY, fontSize=12, leading=18
    )

    elements = []

    # Titre
    elements.append(Paragraph("Royaume du Maroc", style_center))
    elements.append(Paragraph("Ministère de l’Intérieur", style_center))
    elements.append(Paragraph("Bureau de l’État Civil", style_center))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph("EXTRAIT D’ACTE DE MARIAGE", style_center))
    elements.append(Spacer(1, 12))

    # Texte principal
    texte = f"""
    Devant les deux Adouls soussignés, ont comparu ce jour, dans la ville de {ville_mariage}, l'époux et
    l'épouse, identifiés comme suit :<br/><br/>
    L'Époux : Monsieur {nom_homme}, fils de {pere_homme} et de {mere_homme}, né le {date_naissance_homme} à {lieu_naissance_homme}, de profession {profession_homme}.<br/>
    L'Épouse : Mademoiselle {nom_femme}, fille de {pere_femme} et de {mere_femme}, née le {date_naissance_femme} à {lieu_naissance_femme}, de profession {profession_femme}.<br/><br/>
    Après s'être assurés de leur pleine capacité légale et de l'absence de tout empêchement à mariage,
    l'Époux a formulé l'offre de mariage, et l'Épouse a accepté cette union légale, basée sur la
    volonté libre et éclairée et l'accord mutuel, conformément aux préceptes de l'Islam et aux dispositions
    du Code de la Famille (Moudawana).<br/><br/>
    Le montant de la dot (Sadaq) a été fixé à la somme de {montant_dot}, dont une partie a été versée immédiatement.
    Les époux ont confirmé avoir été informés de leurs droits et obligations mutuels, incluant l'entretien de la famille
    par l'époux. Le contrat est ainsi conclu et acté.<br/><br/>
    Document généré électroniquement. Officier de l’État Civil.
    """
    elements.append(Paragraph(texte, style_justify))

    doc.build(elements)
    buffer.seek(0)
    return buffer.read()

# =========================
# ENVOI EMAIL
# =========================
def send_email(to_email, pdf_bytes, subject="Votre document", filename="document.pdf"):
    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = 'exemple@gmail.com'
    msg['To'] = to_email
    msg.set_content('Veuillez trouver ci-joint votre document en PDF.')
    msg.add_attachment(pdf_bytes, maintype='application', subtype='pdf', filename=filename)
    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
        smtp.login('exemple@gmail.com', 'password')  # diro hna gmail wle code dyal python app --> Activer la validation en deux étapes (2FA) sur ton compte Google #Aller dans Sécurité → Mots de passe des applications Générer un mot de passe pour :#Application : Mail Appareil : Autre / Script Python
        smtp.send_message(msg)

# =========================
# RPC ENDPOINT (fusionné)
# =========================
def rpc_success(result, rpc_id):
    return {
        "jsonrpc": "2.0",
        "result": result,
        "id": rpc_id
    }

def rpc_error(message, rpc_id=None):
    return {
        "jsonrpc": "2.0",
        "error": {
            "message": message
        },
        "id": rpc_id
    }
    
    
@app.post("/rpc")
async def rpc_request_handler(request: Request):
    """
    Handler RPC corrigé avec gestion complète des erreurs et récupération sécurisée de id_user.
    """
    # Lecture JSON sécurisée
    try:
        data = await request.json()
    except Exception as e:
        print(f"❌ Erreur parsing JSON: {e}")
        return rpc_error("Format JSON invalide", None)

    method = data.get("method")
    params = data.get("params", {})
    rpc_id = data.get("id")

    print(f"📥 RPC Request - Method: {method}, ID: {rpc_id}")

    try:
        result = None

        # ✅ CORRECTION : Toutes les méthodes de demande nécessitent JWT
        jwt_methods = [
            "get_user_profile", 
            "update_profile_image", 
            "change_password", 
            "get_user_requests",
            "submit_demande",
            "submit_demande_mariage",
            "submit_demande_passeport",
            "delete_request"  
        ]
        
        id_user = None

        if method in jwt_methods:
            authorization = request.headers.get("Authorization")
            print(f"🔍 Authorization header: {authorization}")
            
            if not authorization:
                return rpc_error("Non authentifié - veuillez vous connecter", rpc_id)
            
            try:
                token = authorization.replace("Bearer ", "")
                payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
                id_user = payload.get("id_user")
                
                print(f"✅ ID User récupéré du token: {id_user}")
                
                if not id_user:
                    return rpc_error("Utilisateur introuvable dans le token", rpc_id)
                    
            except jwt.ExpiredSignatureError:
                print("❌ Token expiré")
                return rpc_error("Votre session a expiré, veuillez vous reconnecter", rpc_id)
            except JWTError as e:
                print(f"❌ Erreur JWT: {e}")
                return rpc_error("Token invalide", rpc_id)

        # ----------------------
        # SIGNUP USER
        # ----------------------
        if method == "signup_user":
            allowed_keys = ["nom", "prenom", "cin", "adresse", "telephone", "email", "password", "image"]
            filtered_params = {k: v for k, v in params.items() if k in allowed_keys}
            print("📝 Signup params (sans image):", {k: v for k, v in filtered_params.items() if k != 'image'})
            result = await handle_signup_user(**filtered_params)

        # ----------------------
        # LOGIN USER
        # ----------------------
        elif method == "login_user":
            allowed_keys = ["email", "password"]
            filtered_params = {k: v for k, v in params.items() if k in allowed_keys}
            result = await handle_login_user(**filtered_params)

        # ----------------------
        # GET USER PROFILE
        # ----------------------
        elif method == "get_user_profile":
            result = await handle_get_user_profile(id_user)
            
        elif method == "delete_request":
            print(f"🗑️ Suppression demande pour user_id: {id_user}")
            id_demande = params.get("id_demande")
            
            if not id_demande:
                return rpc_error("ID de demande manquant", rpc_id)
            
            result = await handle_delete_request(id_user=id_user, id_demande=id_demande)

        # ----------------------
        # UPDATE PROFILE IMAGE
        # ----------------------
        elif method == "update_profile_image":
            image_base64 = params.get("image_base64")
            filename = params.get("filename")
            if not image_base64 or not filename:
                return rpc_error("Aucun fichier fourni", rpc_id)

            ext = filename.split('.')[-1].lower()
            if ext not in ["jpg", "jpeg", "png"]:
                return rpc_error("Extension non autorisée", rpc_id)

            save_dir = "static/uploads/profiles"
            os.makedirs(save_dir, exist_ok=True)

            try:
                image_bytes = base64.b64decode(image_base64)
            except Exception:
                return rpc_error("Base64 invalide", rpc_id)

            timestamp = int(time.time())
            hash_suffix = hashlib.md5(image_bytes[:1024]).hexdigest()[:8]
            filename_unique = f"profile_{timestamp}_{hash_suffix}.{ext}"
            save_path = os.path.join(save_dir, filename_unique)

            with open(save_path, "wb") as f:
                f.write(image_bytes)

            # Mise à jour DB
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE Utilisateur SET image_profil = ? WHERE id_user = ?",
                (f"uploads/profiles/{filename_unique}", id_user)
            )
            conn.commit()
            cursor.close()
            conn.close()

            return rpc_success({"image_path": f"uploads/profiles/{filename_unique}"}, rpc_id)

        # ----------------------
        # CHANGE PASSWORD
        # ----------------------
        elif method == "change_password":
            result = await handle_change_password(
                id_user=id_user,
                old_password=params.get("old_password"),
                new_password1=params.get("new_password1"),
                new_password2=params.get("new_password2")
            )

        # ----------------------
        # SUBMIT DEMANDE NAISSANCE
        # ----------------------
        elif method == "submit_demande":
            print(f"📝 Traitement demande naissance pour user_id: {id_user}")
            allowed_keys = ["nom", "prenom", "date_naissance", "lieu_naissance",
                            "nationalite", "sexe", "nom_pere", "prenom_pere",
                            "nom_mere", "prenom_mere", "email"]
            filtered_params = {k: v for k, v in params.items() if k in allowed_keys}
            result = await handle_submit_demande(id_user=id_user, **filtered_params)

        # ----------------------
        # SUBMIT DEMANDE MARIAGE
        # ----------------------
        elif method == "submit_demande_mariage":
            print(f"💍 Traitement demande mariage pour user_id: {id_user}")
            allowed_keys = ["nom_femme", "profession_femme", "date_naissance_femme",
                            "lieu_naissance_femme", "pere_femme", "mere_femme",
                            "nom_homme", "profession_homme", "date_naissance_homme",
                            "lieu_naissance_homme", "pere_homme", "mere_homme", "email"]
            filtered_params = {k: v for k, v in params.items() if k in allowed_keys}
            result = await handle_submit_demande_mariage(id_user=id_user, **filtered_params)

        # ----------------------
        # SUBMIT DEMANDE PASSEPORT
        # ----------------------
        elif method == "submit_demande_passeport":
            print(f"✈️ Traitement demande passeport pour user_id: {id_user}")
            result = await handle_submit_passeport(id_user=id_user, **params)

        # ----------------------
        # GET USER REQUESTS - ✅ VERSION CORRIGÉE
        # ----------------------
        elif method == "get_user_requests":
            print(f"🔍 Récupération des demandes pour user_id: {id_user}")
            
            conn = get_connection()
            cursor = conn.cursor()
            
            try:
                # Requête SQL
                cursor.execute("""
                    SELECT 
                        d.id_demande, 
                        d.type_document, 
                        d.date_demande, 
                        d.statut,
                        u.nom, 
                        u.prenom
                    FROM Demande d
                    LEFT JOIN Utilisateur u ON d.id_user = u.id_user
                    WHERE d.id_user = ?
                    ORDER BY d.date_demande DESC
                """, (id_user,))
                
                rows = cursor.fetchall()
                print(f"✅ Nombre de demandes trouvées en BD: {len(rows)}")
                
                demandes = []
                
                for row in rows:
                    id_demande, type_document, date_demande, statut, nom, prenom = row
                    
                    # Formatage de la date
                    if isinstance(date_demande, datetime):
                        date_str = date_demande.strftime("%d/%m/%Y")
                    else:
                        date_str = str(date_demande)
                    
                    # ✅ Normalisation du statut pour CSS
                    statut_lower = statut.lower().replace(" ", "_") if statut else "en_cours"
                    
                    # Icônes pour les types de documents
                    if type_document == "ACTE_NAISSANCE":
                        doc_icon = "fa-id-card"
                    elif type_document == "ACTE_MARIAGE":
                        doc_icon = "fa-ring"
                    elif type_document.lower() == "passeport":
                        doc_icon = "fa-passport"
                    else:
                        doc_icon = "fa-file"
                    
                    # Icônes pour les statuts
                    if statut_lower == "en_cours":
                        status_icon = "fa-clock"
                    elif statut_lower == "approuve":
                        status_icon = "fa-check-circle"
                    elif statut_lower == "rejete":
                        status_icon = "fa-times-circle"
                    else:
                        status_icon = "fa-info-circle"
                    
                    # ✅ Construction de l'objet avec statut_class
                    demande_obj = {
                        "id_demande": id_demande,
                        "type_document": type_document,
                        "document_icon": doc_icon,
                        "date_demande": date_str,
                        "statut": statut,  # Statut original pour affichage
                        "statut_class": statut_lower,  # ✅ Statut normalisé pour CSS
                        "status_icon": status_icon,
                        "nom_user": nom or "Inconnu",
                        "prenom_user": prenom or ""
                    }
                    
                    demandes.append(demande_obj)
                    print(f"📄 Demande formatée: ID={id_demande}, Statut={statut}, Classe={statut_lower}")
                
                result = demandes
                print(f"✅ {len(demandes)} demande(s) retournée(s)")
                
            except Exception as e:
                print(f"❌ Erreur lors de la récupération des demandes: {str(e)}")
                import traceback
                traceback.print_exc()
                raise ValueError(f"Erreur lors de la récupération des demandes: {str(e)}")
                
            finally:
                cursor.close()
                conn.close()

        else:
            print(f"⚠️ Méthode inconnue: {method}")
            return JSONResponse({
                "jsonrpc": "2.0",
                "error": {"code": -32601, "message": f"Méthode inconnue: {method}"},
                "id": rpc_id
            }, status_code=404)

        return rpc_success(result, rpc_id)

    except ValueError as ve:
        print(f"⚠️ Erreur de validation - {method}: {str(ve)}")
        return rpc_error(str(ve), rpc_id)

    except Exception as e:
        print(f"❌ Erreur interne - {method}: {str(e)}")
        import traceback
        traceback.print_exc()
        return rpc_error("Erreur interne du serveur", rpc_id)



# ======================
# HANDLERS SIGNUP 
# =========================

async def handle_signup_user(
    nom: str,
    prenom: Optional[str] = None,
    cin: Optional[str] = None,
    adresse: Optional[str] = None,
    telephone: Optional[str] = None,
    email: Optional[str] = None,
    password: Optional[str] = None,
    image: Optional[str] = None
):
    """
    Handler corrigé pour l'inscription avec gestion complète des erreurs
    """
    
    # ===================================
    # BUG FIX #1: VALIDATION RENFORCÉE
    # ===================================
    if not nom or not nom.strip():
        raise ValueError("Le nom est obligatoire")
    
    if not email or not email.strip():
        raise ValueError("L'email est obligatoire")
    
    if not password:
        raise ValueError("Le mot de passe est obligatoire")
    
    if len(password) < 8:
        raise ValueError("Le mot de passe doit contenir au moins 8 caractères")
    
    # Validation format email
    import re
    email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(email_regex, email):
        raise ValueError("Format d'email invalide")
    
    # Nettoyage des données
    nom = nom.strip()
    email = email.strip().lower()
    prenom = prenom.strip() if prenom else None
    cin = cin.strip() if cin else None
    adresse = adresse.strip() if adresse else None
    telephone = telephone.strip() if telephone else None
    
    # ===================================
    # BUG FIX #2: TRAITEMENT IMAGE AMÉLIORÉ
    # ===================================
    image_filename = None
    
    if image:
        try:
            # Vérifier le format Base64
            if image.startswith('data:image'):
                # Extraire le type et les données
                header, image_data = image.split(',', 1)
                image_type = header.split(';')[0].split('/')[1]
                
                # Types autorisés
                allowed_types = ['jpeg', 'jpg', 'png', 'webp']
                if image_type.lower() not in allowed_types:
                    raise ValueError("Format d'image non autorisé. Utilisez JPG, PNG ou WEBP")
                
                # Décoder Base64
                image_bytes = base64.b64decode(image_data)
                
                # Validation taille (5MB max)
                if len(image_bytes) > 5 * 1024 * 1024:
                    raise ValueError("La taille de l'image ne doit pas dépasser 5 MB")
                
                # Créer nom de fichier unique
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                hash_suffix = hashlib.md5(image_bytes[:1024]).hexdigest()[:8]
                image_filename = f"profile_{timestamp}_{hash_suffix}.{image_type}"
                
                # Créer le dossier si nécessaire
                upload_dir = os.path.join('static', 'uploads', 'profiles')
                os.makedirs(upload_dir, exist_ok=True)
                
                # Sauvegarder l'image
                image_path = os.path.join(upload_dir, image_filename)
                with open(image_path, 'wb') as f:
                    f.write(image_bytes)
                
                # Chemin relatif pour la BD
                image_filename = f"uploads/profiles/{image_filename}"
                
                print(f"✅ Image sauvegardée: {image_filename}")
                
            else:
                raise ValueError("Format d'image invalide. Attendu: data:image/...")
                
        except ValueError as ve:
            # Relancer les erreurs de validation
            raise ve
        except Exception as e:
            print(f"❌ Erreur traitement image: {str(e)}")
            raise ValueError(f"Erreur lors du traitement de l'image: {str(e)}")
    
    # ===================================
    # BUG FIX #3: HASH MOT DE PASSE
    # ===================================
    try:
        hashed_pwd = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    except Exception as e:
        raise ValueError(f"Erreur lors du cryptage du mot de passe: {str(e)}")
    
    # ===================================
    # BUG FIX #4: INSERTION BD CORRIGÉE
    # ===================================
    conn = None
    cursor = None
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Vérifier si email existe déjà
        cursor.execute(
            "SELECT COUNT(*) FROM Utilisateur WHERE email = ?",
            (email,)
        )
        if cursor.fetchone()[0] > 0:
            raise ValueError("Cette adresse email est déjà utilisée")
        
        # Vérifier si CIN existe déjà (si fourni et non vide)
        if cin:
            cursor.execute(
                "SELECT COUNT(*) FROM Utilisateur WHERE cin = ?",
                (cin,)
            )
            if cursor.fetchone()[0] > 0:
                raise ValueError("Ce numéro CIN est déjà utilisé")
        
        # BUG FIX: Utiliser 'image_profil' au lieu de 'image'
        # et gérer la date de création
        cursor.execute("""
            INSERT INTO Utilisateur
            (nom, prenom, cin, adresse, telephone, email, pwd, image_profil)
            OUTPUT INSERTED.id_user
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            nom,
            prenom,
            cin,
            adresse,
            telephone,
            email,
            hashed_pwd,
            image_filename
        ))
        
        # Récupérer l'ID de l'utilisateur créé
        row = cursor.fetchone()
        if not row:
            raise ValueError("Erreur lors de la récupération de l'ID utilisateur")
        
        user_id = row[0]
        conn.commit()
        
        print(f"✅ Utilisateur créé avec succès - ID: {user_id}")
        
        return {
            "success": True,
            "message": "Inscription réussie !",
            "user_id": user_id,
            "email": email
        }
        
    except ValueError as ve:
        # Rollback et suppression de l'image si erreur
        if conn:
            conn.rollback()
        
        if image_filename:
            try:
                full_path = os.path.join('static', image_filename)
                if os.path.exists(full_path):
                    os.remove(full_path)
                    print(f"🗑️ Image supprimée suite à l'erreur: {full_path}")
            except Exception as e:
                print(f"⚠️ Erreur lors de la suppression de l'image: {e}")
        
        # Relancer l'erreur de validation
        raise ve
        
    except Exception as e:
        # Erreur inattendue
        print(f"❌ Erreur inattendue lors de l'inscription: {str(e)}")
        
        if conn:
            conn.rollback()
        
        # Supprimer l'image en cas d'erreur
        if image_filename:
            try:
                full_path = os.path.join('static', image_filename)
                if os.path.exists(full_path):
                    os.remove(full_path)
            except:
                pass
        
        raise ValueError(f"Erreur lors de l'inscription: {str(e)}")
        
    finally:
        # BUG FIX #5: Fermeture sécurisée des connexions
        if cursor:
            try:
                cursor.close()
            except:
                pass
        
        if conn:
            try:
                conn.close()
            except:
                pass


# =========================
# HANDLERS LOGIN
# =========================

async def handle_login_user(email: str = None, password: str = None):
    if not email or not password:
        raise ValueError("Email et mot de passe sont obligatoires")

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT id_user, nom, email, pwd
            FROM Utilisateur
            WHERE email = ?
        """, (email,))
        row = cursor.fetchone()
        if not row:
            raise ValueError("Email ou mot de passe incorrect")

        id_user, nom, email_db, hashed_pwd = row
        if isinstance(hashed_pwd, memoryview):
            hashed_pwd = hashed_pwd.tobytes()
        if not bcrypt.checkpw(password.encode("utf-8"), hashed_pwd):
            raise ValueError("Email ou mot de passe incorrect")

        token = create_token(id_user)

        return {
            "message": "Connexion réussie",
            "user": {
                "id_user": id_user,
                "nom": nom,
                "email": email_db
            },
            "token": token   # ✅ OBLIGATOIRE
        }
    finally:
        cursor.close()
        conn.close()





# =========================
# HANDLERS NAISSANCE 
# =========================
async def handle_submit_demande(
    id_user: int,
    nom, prenom, date_naissance, lieu_naissance,
    nationalite, sexe, nom_pere, prenom_pere, nom_mere, prenom_mere, email
):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
        INSERT INTO Demande (id_user, type_document, date_demande, statut)
        OUTPUT INSERTED.id_demande
        VALUES (?, ?, GETDATE(), ?)
        """, (id_user, 'ACTE_NAISSANCE', 'EN_COURS'))
        id_demande = cursor.fetchone()[0]

        cursor.execute("""
        INSERT INTO acte_naissance
        (nom, prenom, date_naissance, lieu_naissance, nationalite, sexe,
         nom_pere, prenom_pere, nom_mere, prenom_mere, id_demande)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (nom, prenom, date_naissance, lieu_naissance, nationalite, sexe,
              nom_pere, prenom_pere, nom_mere, prenom_mere, id_demande))
        conn.commit()
    finally:
        cursor.close()
        conn.close()

    pdf_bytes = generate_pdf_naissance(nom, prenom, date_naissance, lieu_naissance,
                                       nationalite, sexe, nom_pere, nom_mere)
    send_email(email, pdf_bytes, subject="Votre acte de naissance", filename="Acte_de_naissance.pdf")
    return {"message": "Demande enregistrée avec succès", "id_demande": id_demande}


# =========================
# HANDLERS MARIAGE
# =========================


async def handle_submit_demande_mariage(
    id_user: int,
    nom_femme, profession_femme, date_naissance_femme, lieu_naissance_femme, pere_femme, mere_femme,
    nom_homme, profession_homme, date_naissance_homme, lieu_naissance_homme, pere_homme, mere_homme,
    email
):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
        INSERT INTO Demande (id_user, type_document, date_demande, statut)
        OUTPUT INSERTED.id_demande
        VALUES (?, ?, GETDATE(), ?)
        """, (id_user, 'ACTE_MARIAGE', 'EN_COURS'))
        id_demande = cursor.fetchone()[0]

        cursor.execute("""
        INSERT INTO acte_mariage
        (nom_femme, profession_femme, date_naissance_femme, lieu_naissance_femme, pere_femme, mere_femme,
         nom_homme, profession_homme, date_naissance_homme, lieu_naissance_homme, pere_homme, mere_homme, id_demande)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (nom_femme, profession_femme, date_naissance_femme, lieu_naissance_femme, pere_femme, mere_femme,
              nom_homme, profession_homme, date_naissance_homme, lieu_naissance_homme, pere_homme, mere_homme,
              id_demande))
        conn.commit()
    finally:
        cursor.close()
        conn.close()

    pdf_bytes = generate_pdf_mariage(
        nom_femme, profession_femme, date_naissance_femme, lieu_naissance_femme, pere_femme, mere_femme,
        nom_homme, profession_homme, date_naissance_homme, lieu_naissance_homme, pere_homme, mere_homme
    )
    send_email(email, pdf_bytes, subject="Votre acte de mariage", filename="Acte_de_mariage.pdf")
    return {"message": "Demande enregistrée avec succès", "id_demande": id_demande}

# =========================
# HANDLER PASSEPORT 
# =========================

async def handle_submit_passeport(
    id_user: int,
    code_timbre: str,
    cnie: str,
    nom: str,
    prenom: str,
    jour_naissance: str,
    mois_naissance: str,
    annee_naissance: str,
    date_naissance: str,
    sexe: str,
    lieu_naissance: str,
    pays_naissance: str,
    telephone: str,
    email: str,
    adresse_postale: str,
    ville: str,
    code_postal: str,
    pays_residence: str
):
    date_naissance_dt = datetime.strptime(date_naissance, "%d-%m-%Y")
    MAX_CODE_TIMBRE = 20
    if len(code_timbre) > MAX_CODE_TIMBRE:
        raise ValueError(f"Le code_timbre est trop long (max {MAX_CODE_TIMBRE} caractères).")

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
        INSERT INTO Demande (id_user, type_document, date_demande, statut)
        OUTPUT INSERTED.id_demande
        VALUES (?, ?, GETDATE(), ?)
        """, (id_user, 'Passeport', 'EN_COURS'))
        id_demande = cursor.fetchone()[0]

        cursor.execute("""
            INSERT INTO demande_passeport
            (code_timbre, cnie, nom, prenom, date_naissance, jour_naissance, mois_naissance, annee_naissance,
             lieu_naissance, pays_naissance, sexe, telephone, email, adresse_postale, ville, code_postal, pays_residence, date_demande,id_demande)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, GETDATE(), ?)
        """, (
            code_timbre, cnie, nom, prenom, date_naissance_dt, jour_naissance, mois_naissance, annee_naissance,
            lieu_naissance, pays_naissance, sexe, telephone, email, adresse_postale, ville, code_postal, pays_residence, id_demande
        ))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()

    return {"message": "Votre demande de passeport a été ajoutée avec succès", "id_demande": id_demande} 


async def handle_get_user_profile(id_user: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id_user, nom, prenom, cin, adresse, telephone, email, image_profil
        FROM utilisateur
        WHERE id_user = ?
    """, (id_user,))
    
    row = cursor.fetchone()
    if not row:
        raise Exception("Utilisateur introuvable")
    
    return {
        "id_user": row[0],
        "nom": row[1],
        "prenom": row[2],
        "cin": row[3],
        "adresse": row[4],
        "telephone": row[5],
        "email": row[6],
        "profile_image": row[7]  # correspond à image_profil
    }


async def handle_change_password(
    id_user: int,
    old_password: str,
    new_password1: str,
    new_password2: str
):
    # 1️⃣ Vérifications de base
    if not old_password or not new_password1 or not new_password2:
        raise ValueError("Tous les champs sont obligatoires")

    if new_password1 != new_password2:
        raise ValueError("Les nouveaux mots de passe ne correspondent pas")

    if len(new_password1) < 8:
        raise ValueError("Le nouveau mot de passe doit contenir au moins 8 caractères")

    conn = get_connection()
    cursor = conn.cursor()

    try:
        # 2️⃣ Récupérer le mot de passe actuel
        cursor.execute(
            "SELECT pwd FROM Utilisateur WHERE id_user = ?",
            (id_user,)
        )
        row = cursor.fetchone()

        if not row:
            raise ValueError("Utilisateur introuvable")

        hashed_pwd = row[0]

        if isinstance(hashed_pwd, memoryview):
            hashed_pwd = hashed_pwd.tobytes()

        # 3️⃣ Vérifier l'ancien mot de passe
        if not bcrypt.checkpw(old_password.encode("utf-8"), hashed_pwd):
            raise ValueError("Ancien mot de passe incorrect")

        # 4️⃣ Hasher le nouveau mot de passe
        new_hashed_pwd = bcrypt.hashpw(
            new_password1.encode("utf-8"),
            bcrypt.gensalt()
        )

        # 5️⃣ Mise à jour BD
        cursor.execute(
            "UPDATE Utilisateur SET pwd = ? WHERE id_user = ?",
            (new_hashed_pwd, id_user)
        )

        conn.commit()

        return {
            "success": True,
            "message": "Mot de passe modifié avec succès"
        }

    finally:
        cursor.close()
        conn.close()

  



async def update_profile_image(params: dict):
    image_base64 = params.get("image_base64")
    filename = params.get("filename")

    if not image_base64 or not filename:
        raise HTTPException(status_code=400, detail="Aucun fichier fourni")

    ext = filename.split('.')[-1].lower()
    if ext not in ["jpg", "jpeg", "png"]:
        raise HTTPException(status_code=400, detail="Extension non autorisée")

    # Créer le dossier si nécessaire
    save_dir = "static/uploads/profiles"
    os.makedirs(save_dir, exist_ok=True)

    # Décoder Base64
    try:
        image_bytes = base64.b64decode(image_base64)
    except Exception:
        raise HTTPException(status_code=400, detail="Base64 invalide")

    save_path = os.path.join(save_dir, filename)
    with open(save_path, "wb") as f:
        f.write(image_bytes)

    # Mettre à jour la DB ici
    # db.update_user_profile_image(user_id, save_path)

    return {"image_path": f"uploads/profiles/{filename}"}

async def handle_delete_request(id_user: int, id_demande: str):
    """
    Supprime une demande de la base de données.
    Vérifie que la demande appartient bien à l'utilisateur.
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # 1️⃣ Vérifier que la demande existe et appartient à l'utilisateur
        cursor.execute("""
            SELECT id_demande, type_document
            FROM Demande
            WHERE id_demande = ? AND id_user = ?
        """, (id_demande, id_user))
        
        row = cursor.fetchone()
        
        if not row:
            raise ValueError("Demande introuvable ou vous n'êtes pas autorisé à la supprimer")
        
        demande_id, type_doc = row
        print(f"🗑️ Suppression de la demande {demande_id} de type {type_doc}")
        
        # 2️⃣ Supprimer les données associées selon le type de document
        if type_doc == "ACTE_NAISSANCE":
            cursor.execute("""
                DELETE FROM acte_naissance
                WHERE id_demande = ?
            """, (id_demande,))
            print(f"✅ Données acte_naissance supprimées")
            
        elif type_doc == "ACTE_MARIAGE":
            cursor.execute("""
                DELETE FROM acte_mariage
                WHERE id_demande = ?
            """, (id_demande,))
            print(f"✅ Données acte_mariage supprimées")
            
        elif type_doc.lower() == "passeport":
            cursor.execute("""
                DELETE FROM demande_passeport
                WHERE id_demande = ?
            """, (id_demande,))
            print(f"✅ Données demande_passeport supprimées")
        
        # 3️⃣ Supprimer la demande principale
        cursor.execute("""
            DELETE FROM Demande
            WHERE id_demande = ?
        """, (id_demande,))
        
        conn.commit()
        print(f"✅ Demande {id_demande} supprimée avec succès")
        
        return {
            "success": True,
            "message": "Demande supprimée avec succès",
            "id_demande": id_demande
        }
        
    except ValueError as ve:
        conn.rollback()
        raise ve
        
    except Exception as e:
        conn.rollback()
        print(f"❌ Erreur lors de la suppression: {str(e)}")
        raise ValueError(f"Erreur lors de la suppression de la demande: {str(e)}")
        
    finally:
        cursor.close()
        conn.close()


