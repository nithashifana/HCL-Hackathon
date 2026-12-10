import argparse
import json
from src.resolver import analyze_rag

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--title',default='VPN authentication failure')
    p.add_argument('--description',default='My VPN rejects my password after a password change.')
    p.add_argument('--application',default='')
    args=p.parse_args()
    result=analyze_rag(vars(args))
    print(json.dumps(result,indent=2,ensure_ascii=False))

if __name__=='__main__': main()
