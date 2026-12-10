import argparse
from src.similarity import BASE_DIR, build_index

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--dataset', default=BASE_DIR/'data'/'retrieval_full_history.csv')
    a = p.parse_args()
    build_index(a.dataset)
