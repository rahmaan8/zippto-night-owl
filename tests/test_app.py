"""Run with python tests/test_app.py after installing requirements.txt."""
from streamlit.testing.v1 import AppTest
app=AppTest.from_file('../streamlit_app.py',default_timeout=30).run()
assert not app.exception,app.exception
assert app.metric[0].value=='29,343' and app.metric[3].value=='−₹21.52'
app.selectbox[0].select('Hyderabad').run()
assert app.metric[3].value=='−₹52.14'
app.selectbox[1].select('Day').run()
app.selectbox[2].select(2).run()
app.selectbox[3].select('control').run()
app.selectbox[4].select('SHYD01').run()
assert not app.exception and int(app.metric[0].value.replace(',',''))>0
app.text_input[0].set_value('night margin in Mumbai week 2')
app.button[0].click().run()
assert 'Mumbai' in app.info[-1].value and 'Night' in app.info[-1].value
print('Streamlit smoke checks passed')
