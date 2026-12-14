from streamlit.testing.v1 import AppTest

app = AppTest.from_file("../streamlit_app.py", default_timeout=45).run()
assert not app.exception, app.exception
periods = app.sidebar.selectbox[0].options
assert len(periods) >= 12
app.sidebar.selectbox[0].select("Q3 2026").run()
assert app.metric[-1].value == "10"
app.number_input[0].set_value(500).run()
assert app.metric[-1].value == "1"
for view in ["Exposure history", "Large changes", "Holdings"]:
    app.radio[0].set_value(view).run()
    for quarter in periods:
        app.sidebar.selectbox[0].select(quarter).run()
        assert not app.exception, (view, quarter, app.exception)
        if view == "Exposure history":
            assert len(app.dataframe[0].value) == len(periods) - periods.index(quarter)
        if view == "Large changes" and quarter == "Q3 2026":
            assert len(app.dataframe[0].value) == 1
app.sidebar.selectbox[0].select("Q3 2026").run()
app.main.selectbox[0].select("Chips").run()
assert set(app.dataframe[0].value.Group) == {"Chips"}
print("Passed all views, quarters, holdings filter and alert checks")
