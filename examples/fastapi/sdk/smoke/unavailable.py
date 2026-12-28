from app import MockGateway, create_app
store = MockGateway()
store.unavailable = True
app = create_app(store=store)
