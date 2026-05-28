# 通过此方法，实现提示词文档内容的读取，通过传入提示词文档的名字，进而读取其中内容
from pathlib import Path


def  load_prompt(name:str):
    path = Path(__file__).parents[2] / 'prompts' / f"{name}.prompt"
    return path.read_text(encoding='utf-8')

if __name__ =='__main__':
    result =  load_prompt('correct_sql')
    print(result)