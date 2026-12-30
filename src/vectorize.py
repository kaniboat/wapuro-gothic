from outline import vectorize
import json
if __name__=='__main__':
    cfg=json.load(open('settings.json'))
    vectorize('work/bitmap',cfg['size'],cfg['workers'])
