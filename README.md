# Firestar’s Workshop

This is the example repo that comes with ZeroG. If you removed it, go to **Galaxy → ZeroG → Sources**, pick **GitHub** and enter `firestar5683/ZeroG`.

[**Make your own module**](HOWTO.md) · [Instructions for your AI agent](ZEROG_AGENT.md)

| Module | What you're getting |
| --- | --- |
| [StarBoard](modules/starboard) | Six styles for the onroad screen and Galaxy. To mix panels, road colors and widgets, open **Installed** and tap **Settings** on StarBoard. |
| [Sad Trombone](modules/sad-trombone) | Plays a sad trombone when you engage. Works with or without StarBoard. |
| [Dodge Intrepid Port](modules/dodge-intrepid) | Install it and restart to add a 2003 Dodge Intrepid to the vehicle list. Yes, you can select it. No, it won't drive a Dodge Intrepid. Dashcam Mode only. Switch back to Auto before removing it. |

## ZeroG Studio

From this folder, run `python3 zerog.py studio --starpilot ../StarPilot` and open the local link. Use the path to a StarPilot checkout you trust.

Try **API explorer → carState → vEgo** to build a dashboard. Studio generates the Python service and manifest. Use **Replay** to feed it sample data and **Manifest** to edit the listing and cards. [See how to preview it, check other releases and try it on your comma](HOWTO.md#zerog-studio).

[Make your own StarBoard theme](HOWTO.md#make-a-starboard-theme)
