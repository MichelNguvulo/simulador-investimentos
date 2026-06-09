content = open('app.py', encoding='utf-8').read() 
content = content.replace('R$', 'Kz') 
open('app.py', 'w', encoding='utf-8').write(content) 
