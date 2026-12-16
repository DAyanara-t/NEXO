from pathlib import Path
import secrets
root=Path(__file__).resolve().parents[1]
target=root/'.env'
if target.exists():
    print('.env ya existe; se conserva sin cambios.')
else:
    text=(root/'.env.example').read_text(encoding='utf-8')
    for name in ['API_KEY','POSTGRES_PASSWORD','N8N_ENCRYPTION_KEY']:
        text=text.replace(f'{name}=CAMBIAR_POR_SECRETO_LARGO',f'{name}={secrets.token_hex(24)}')
    target.write_text(text,encoding='utf-8')
    print('.env creado. Abre el archivo en VS Code y copia API_KEY al panel y a la credencial Header Auth de n8n.')
