"""Genera workflows importables; nunca incluye secretos ni IDs de credenciales."""
from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]/'workflows'

def node(name,type,parameters,pos,version=1):
    return {'id':name.lower().replace(' ','-'),'name':name,'type':'n8n-nodes-base.'+type,'typeVersion':version,'position':pos,'parameters':parameters}

def http(name,path,pos,method='GET',body=None,binary=False):
    p={'url':'http://api:8000'+path,'method':method,'authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','options':{'timeout':60000}}
    if path.startswith('='):
        p['url']=path
    if body is not None:
        p.update(sendBody=True,specifyBody='json',jsonBody=body)
    if binary:
        p['options']['response']={'response':{'responseFormat':'file','outputPropertyName':'data'}}
    return node(name,'httpRequest',p,pos,4.2)

def save(filename,name,nodes,edges):
    c={}
    for src,dst,index in edges:
        if src not in c:c[src]={'main':[]}
        while len(c[src]['main'])<=index:c[src]['main'].append([])
        c[src]['main'][index].append({'node':dst,'type':'main','index':0})
    data={'name':name,'nodes':nodes,'connections':c,'active':False,'settings':{'executionOrder':'v1'},'pinData':{},'tags':[]}
    (root/filename).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')

sample={'message_id':'nexo-demo-001','cliente':'Industrias del Sur SAC','email':'cliente@example.com','texto':'Necesitamos una cotización de Power BI para 50 trabajadores, modalidad virtual, duración de 12 horas.'}
save('01_demo_manual.json','NEXO 01 · Solicitud de demostración',[
    node('Inicio','manualTrigger',{},[0,0]),
    node('Solicitud ejemplo','code',{'jsCode':'return [{json: '+json.dumps(sample,ensure_ascii=False)+'}];'},[240,0],2),
    http('Crear solicitud','/api/requests',[480,0],'POST','={{ JSON.stringify($json) }}')],
    [('Inicio','Solicitud ejemplo',0),('Solicitud ejemplo','Crear solicitud',0)])
save('02_webhook_solicitudes.json','NEXO 02 · Recepción por webhook',[
    node('Entrada autenticada','webhook',{'httpMethod':'POST','path':'nexo-solicitud','authentication':'headerAuth','responseMode':'lastNode','options':{}},[0,0],2),
    http('Procesar solicitud','/api/requests',[260,0],'POST','={{ JSON.stringify($json.body) }}')],
    [('Entrada autenticada','Procesar solicitud',0)])

imap=node('Correo entrante','emailReadImap',{'mailbox':'INBOX','postProcessAction':'nothing','downloadAttachments':False,'format':'resolved','options':{}},[0,0],2)
mapper="""const msg=$json;
const headers=msg.headers || {};
const id=msg.messageId || headers['message-id'];
if (!id) throw new Error('Falta Message-ID; revisa la salida IMAP y el mapeo. No se crea un ID aleatorio.');
const from=msg.from?.value?.[0];
if (!from?.address) throw new Error('No se pudo resolver el remitente IMAP. Ajusta el mapeo según la salida.');
const text=msg.text || msg.textPlain;
if (!text) throw new Error('Se requiere correo con texto plano; HTML/adjuntos fuera de alcance v0.1.');
return [{json:{message_id:String(id),cliente:from.name || from.address,email:from.address,texto:String(text)}}];"""
save('03_correo_imap.json','NEXO 03 · Correo IMAP a solicitud',[
    imap,node('Normalizar mensaje','code',{'jsCode':mapper},[240,0],2),
    http('Registrar correo','/api/requests',[480,0],'POST','={{ JSON.stringify($json) }}')],
    [('Correo entrante','Normalizar mensaje',0),('Normalizar mensaje','Registrar correo',0)])

ready=node('Hay cotizacion','if',{'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'strict','version':2},'conditions':[{'id':'ready','leftValue':'={{ $json.ready }}','rightValue':True,'operator':{'type':'boolean','operation':'true','singleValue':True}}],'combinator':'and'},'options':{}},[480,0],2.2)
pdf=http('Descargar PDF',"={{ 'http://api:8000' + $('Reclamar envio').item.json.pdf_url }}",[720,0],binary=True)
smtp=node('Enviar SMTP','emailSend',{'fromEmail':'ventas@example.com','toEmail':"={{ $('Reclamar envio').item.json.email }}",'subject':"={{ 'Cotización Andes Capacita · ' + $('Reclamar envio').item.json.id }}",'emailFormat':'text','text':"={{ $('Reclamar envio').item.json.borrador }}",'options':{'attachments':'data','appendAttribution':False}},[960,0],2.1)
ack=http('Confirmar envio',"={{ 'http://api:8000/api/requests/' + $('Reclamar envio').item.json.id + '/sent' }}",[1200,0],'POST',"={{ JSON.stringify({delivery_token: $('Reclamar envio').item.json.delivery_token, provider_id: $json.messageId || ('n8n-execution-' + $execution.id)}) }}")
save('04_envio_aprobado_smtp.json','NEXO 04 · Envío SMTP de propuesta aprobada',[
    node('Inicio','manualTrigger',{},[0,-100]),node('Cada minuto','scheduleTrigger',{'rule':{'interval':[{'field':'minutes','minutesInterval':1}]}},[0,100],1.2),http('Reclamar envio','/api/outbox/claim',[240,0],'POST'),ready,pdf,smtp,ack],
    [('Inicio','Reclamar envio',0),('Cada minuto','Reclamar envio',0),('Reclamar envio','Hay cotizacion',0),('Hay cotizacion','Descargar PDF',0),('Descargar PDF','Enviar SMTP',0),('Enviar SMTP','Confirmar envio',0)])
save('05_pendientes_seguimiento.json','NEXO 05 · Consultar seguimientos pendientes',[
    node('Inicio','manualTrigger',{},[0,0]),http('Consultar pendientes','/api/followups',[240,0])],
    [('Inicio','Consultar pendientes',0)])
save('06_alerta_errores.json','NEXO 06 · Alerta de error al operador',[
    node('Error de workflow','errorTrigger',{},[0,0]),
    node('Avisar operador','emailSend',{'fromEmail':'ventas@example.com','toEmail':'operador@example.com','subject':'NEXO: revisar ejecución fallida','emailFormat':'text','text':"={{ 'Revisa el workflow ' + $json.workflow.name + ' en n8n. Ejecución: ' + ($json.execution?.id || 'sin ID') + '. Antes de reintentar un envío comprueba la carpeta de enviados.' }}",'options':{'appendAttribution':False}},[260,0],2.1)],
    [('Error de workflow','Avisar operador',0)])
print('6 workflows generados sin secretos.')
