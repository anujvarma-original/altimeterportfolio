from streamlit.testing.v1 import AppTest

app = AppTest.from_file("../streamlit_app.py", default_timeout=45).run()
assert not app.exception, app.exception
periods = app.sidebar.selectbox[0].options
assert len(periods) >= 12
app.sidebar.selectbox[0].select("Q3 2026").run()
assert app.metric[-1].value == "10"
app.number_input[0].set_value(500).run()
assert app.metric[-1].value == "1"
for quarter in periods:
    app.sidebar.selectbox[0].select(quarter).run()
    assert not app.exception, (quarter, app.exception)
print("Passed all quarters and alert checks")
