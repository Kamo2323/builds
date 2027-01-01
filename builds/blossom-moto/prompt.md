# Hyperrealistic motocross game in the browser

Build the most beautiful motocross game anyone has ever seen in a browser. Visually stunning comes before everything else. Somebody scrolling on a phone has to stop at the first frame and watch to the end. Aim to look better than a finished AAA game on a high end PC.

You are the orchestrator. Decide how everything is done: the plan, the parts, the order, the timings, the checks, how many agents and what each one does. Run a heavy swarm of agents in parallel and give it a hard end time. Nobody will answer questions while you work, so decide yourself.

## What has to exist at the end

1. A video of about 30 s of real gameplay recorded from the game, 1920x1080, 60 fps, with sound, no menu and almost no interface.
2. The playable game it was recorded from. It runs in the browser and starts locally with one command.

## The ride

One continuous ride through blossom mountains high above a sea of clouds, in low golden sun. Three colours carry the picture: pink blossom, red gates, blue grey mountains with one snow capped volcano.

1. **Start.** The first frame has to be stunning at once. The bike stands almost still under a row of red gates, the rear wheel spins, the first petals lift. The rider accelerates hard into the next scene.
2. **Gates.** Full speed through red gates and cherry trees, a tail of pink petals behind the rear wheel, the volcano ahead.
3. **Crest.** Out onto a sharp ridge high above the clouds.
4. **Pillars.** The first big jump, from stone pillar to stone pillar, with the bike sideways.
5. **Waterfall.** The second big jump, past a giant waterfall that drops into the clouds.
6. **Temple.** The rider lands on the roof of a huge temple built into a cliff.
7. **Roof to roof.** Tiles break away under the wheel.
8. **Sky road.** The crazy scene. The rider flies off the last roof into empty air. Stones, gate beams and roof tiles fly in from all sides and lock together into a road under the wheels, through a giant loop above the clouds, and it falls apart again behind the bike.
9. **Branch.** Up a branch as wide as a road on a cherry tree as tall as a skyscraper.
10. **Backflip.** A backflip off the end of the branch. The video stops in the air.

## Fixed rules

- Nobody rides through water. No petal storm, and only a few petals in the air so the picture stays clean.
- Real gameplay from the running game. No generated video or pictures in the film.
- No real brands, logos, text or numbers. A fictional place, no real shrine or temple named.
- Free assets only, with a CC0, MIT or similar licence, listed with their source in CREDITS.md.
- You may start from the open source code of [Down the Wall](https://anstap-ride.pages.dev), a mountain bike ride under the MIT licence. Work on a copy and keep its licence files. The place, the bike, the ride and the sound have to be your own. If someone sees both games and takes them for the same one, it failed.

## Light and realism

- One real sun. The sky is the only second light. No helper lights and no pink haze.
- Worn stones, weathered paint on the gates, dust on the rider's clothes.
- Orange riding gear with two white stripes, so the rider stands out in every scene.
- Keep motion blur low enough that the road stays readable at speed.
- Make one frame in the old and the new look side by side before you change the whole ride.

## How it rides

Research what makes motorbike handling in games satisfying, then build it in.

- The handlebar and the rider's shoulders move in the first frame after a key press. The lean is visible within 100 ms and the path follows within 200 ms.
- Gas, brake and steering belong to the player. No steering help by default. One switch in the pause menu turns riding help on.
- The rear wheel slides on purpose. Dust and tyre sound start with the slide and stop with it.
- A jump is a decision. Hold a key before the edge and let go at the edge. Good timing gives a clearly higher jump.
- The player controls the nose in the air, throws the bike sideways and can do a backflip.
- Landings have a result. Matched wheels keep the speed. A bad angle costs speed or ends in a fall for a reason the player can see.
- The rider's body moves before the bike leans, and knees and elbows take the landing.
- Calculate the engine sound live from the ride.

## Camera

- In the video the camera is calm and cinematic.
- In the played game the camera stays behind the rider in third person the whole time, also through the loop and the ending.

## Checks

- Look at real frames of the running game again and again and compare them with the best looking browser games you can find.
- Measure steering delay with real key presses, before and after each change.
- Test with simulated players who never make mistakes and with beginners who do.
- Record a short preview of the whole ride before the long final recording.
- Record the final video frame by frame, so the speed of the computer does not limit the quality.

## At the end

Finish with the path of the video, how to start the game, the real build time in hours, which code and assets came from others, and an honest list of what is still weak.
