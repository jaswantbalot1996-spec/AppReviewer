import os
import runpy

os.environ['LLM_PROVIDER'] = 'ollama'
os.environ['OLLAMA_MODEL'] = 'llama3.2:latest'

# Execute the theme_extractor module as a script
runpy.run_path('scripts/theme_extractor.py', run_name='__main__')
