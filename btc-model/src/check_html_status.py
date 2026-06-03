import re
with open('documentation/index.html', encoding='utf-8') as f:
    content = f.read()

for coin in ['ALGO', 'EOS', 'DASH', 'FLOW', 'FXS', 'KNC', '1INCH', 'PEPE']:
    m = re.search(r'symbol:"' + coin + r'".*?status:"([^"]+)"', content, re.DOTALL)
    if m:
        print(coin + ': ' + m.group(1))
    else:
        print(coin + ': NOT FOUND')
