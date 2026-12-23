# A real CLI demonstration

This is the recorded result of an actual run of the local CLI with synthetic text and a temporary database, not a speech accuracy claim.

| Original (preserved) | Edited |
|---|---|
| Bonjour, كيفك? Meeting at 2. | Bonjour, كيفك? Meeting at 3. |

Searching for either **2.** or **3.** returned the same entry after closing each CLI process. The original text was still present; the edit was saved separately.

Try it with your own non-sensitive example:

```sh
echo "Bonjour, كيفك? Meeting at 2." | knot-local add
# Replace 1 with the ID reported by add.
echo "Bonjour, كيفك? Meeting at 3." | knot-local edit 1
knot-local search "2."
knot-local search "3."
```

The speech integration is separate from this example. See [verification](verification.md) for what is and is not tested.
