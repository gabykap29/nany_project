import flet.testing as ftt


async def test_home_shows_app_name(flet_app: ftt.FletTestApp):
    tester = flet_app.tester
    await tester.pump_and_settle()
    assert (await tester.find_by_text("APP NANY")).count == 1
    assert (await tester.find_by_text("Mis listas")).count == 1
