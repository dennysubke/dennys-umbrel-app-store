# LiteLLM on Umbrel

An AI gateway for managing model access and team budgets

Open /ui/ and use the admin password shown in Umbrel. In Teams, create a team and set a budget. Configure only trusted endpoints. Review request logging before using sensitive data. This installation uses environment login and an internal PostgreSQL database. Back up the stopped app data and retain the Umbrel recovery material for the encryption key. The proxy has no separate public API port.

The startup adapter keeps browser credentials on same-origin dashboard discovery only. The stock client omits the Umbrel session on that request and rejects the login redirect. The adapter does not change remote requests, authentication rules or the redirect policy. It stops on an unrecognized discovery contract.
