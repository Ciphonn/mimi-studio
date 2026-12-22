# What we learned building Mimi

Read this before changing a mesh, camera or tracking filter. The [portrait comparison](comparison.png) and [expression sheet](Angles.jpg) show earlier visual studies. Use the saved current model for new comparisons.

## Design and construction

**Keep the concept as the identity reference.** Image-to-3D attempts with Tripo and Meshy shifted the work into repeated cleanup. We moved to approved views, Blender Python and repeatable mesh passes. An agent still has to author and inspect real geometry. A frontal picture on a plane can score well against the concept and fail the instant the camera rotates.

**Register before modifying.** Establish ground, center, shoulder line, chin and eyes. Use orthographic cameras for the four guides. Match the lens and pose of the illustration separately. Compare the opposite silhouette and a diagonal after each adjustment. Single-view offsets bent piping and moved trim out of place. Correct the underlying section and refit its attachments. When two guides disagree, record the choice instead of distorting the form to split the error.

**Review the whole figure first.** Verify the spine, pelvis, rib cage, neck transition, clavicles, shoulder blades and back before adding surface detail. Follow the deltoid into the upper arm, both sides of each elbow, the forearm taper, wrist, palm and individual digits. Check the same cross sections in flexion. A correct angle can coexist with a hollow elbow or an inflated shoulder. Inspect the lower body separately down to the soles. Compare skin in the same light. A blue technical surface helps diagnose form, but cannot judge color.

**Keep a continuous body during fitting.** Mimi’s dressed export trims some hidden skin. Removing a garment there cannot recover the missing sections. Preserve a complete fitting copy for a new character. Check the dressed silhouette and contact again after optimizing. At the sleeve opening the boundary samples differed in count, 192 versus 80. Pairing by index was unreliable. Compare along the loop, inspect local depth and test coverage independently of penetration. One lower-error fit opened a hole. Tuck only the affected section, then repeat the raise and wave.

**Construct hair and cloth in depth.** Set roots and variable lock sections before highlights. Inspect the fringe, profile, rear mass, braid and ornaments through a turn. Check the braid wrapping around its path and the bow tied to its anchor. Keep each garment edge attached to its actual surface. Inspect skirt corners, cuff tips and trim from below as well as the portrait camera. A visually clean rest pose can break immediately in motion.

## Skeleton and live movement

**Recover local joint spaces.** Compare world pivots after composing the parents. Mimi’s earlier study measured roughly 24.75 cm shoulder to elbow, 21.16 cm elbow to wrist and 15.23 cm wrist to middle fingertip. These are checks for this character only. Use the new figure’s proportions. Check neck and head pivots, torso and pelvis rotation, shoulder helpers and collar clearance through combined poses.

**Keep left and right consistent.** Body targets in src/rig.ts are in mirrored screen coordinates. Facial suffixes are anatomical. Test a single wink and one lifted hand before tuning both. Arm offsets originate at the shoulder and hand positions are wrist-relative. Preserve bone lengths and solve wrist orientation before adjusting each digit. A frontal webcam is ambiguous about depth. Check a thumb edge-on, a near pinch, a fist and crossed hands.

**Do not solve noise by erasing movement.** The previous distal finger coupling suppressed pronounced independent tip bends. It failed 24 of 90 synthetic digit cases. The current solver gives clear tip motion more weight and retains the tendon prior for small noisy movements. The same 90 cases pass. Check real occlusion and return from tracking loss separately. The synthetic pass cannot establish natural hand motion.

**Separate detector, controller and render time.** Collect frame acquisition, detector completion and draw timing separately. Keep the newest useful frame instead of building a backlog. A brief observed blink can be retained through a slow draw. A missed detection cannot be reconstructed by smoothing. Look at both the first frame after a gap and the settled pose. Test losing one hand while the other stays active.

## Face and speech

**Calibrate before exaggerating.** Relax the eyes and gently close the lips. Use distances relative to the face to reduce scale drift. Measure lip height and width separately around neutral. Changing overall expression gain cannot reliably restore a lost lip seal. Preserve asymmetric winks and gaze during a smile.

**Keep the lip edge shared.** The skin and painted mouth use a common 76-point perimeter. Advance skin and border together. Check the upper and lower arcs, corners, teeth, tongue and throat. Verify head-on and in profile. Test M/B/P for closure, F/V for tooth exposure, TH for tongue, I for width and O/U for rounding. Blend emotion and speech before the final dental controls. Avoid stacking every Blender master at full strength.

**Use the earlier results as context.** In the change from Studio 26 to 27, near-contact counts across three clips within one 30 Hz interval changed from 2/14, 0/1 and 4/9 to 14/14, 1/1 and 9/9. From 27 to 28 the contacts held and width correlations changed from 0.597, 0.501 and 0.542 to 0.900, 0.975 and 0.976. Some vertical steps increased. These historical observations concern those clips only. The source clips are absent here. The included tests check geometry and processing, while Japanese speech timing and device latency still need live review.

## Before another iteration

Write down the defect, the camera or motion interval and the visible change that would justify another pass. Keep the last good candidate unchanged. Try the smallest meaningful local edit and compare both affected views. If two attempts trade one defect for another, revisit the source geometry, pivot or registration. Save the unsuccessful approach in the handoff. Reserve long runs for candidates that survive the short check.
