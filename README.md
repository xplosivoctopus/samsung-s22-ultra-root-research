# Samsung Galaxy S22 Ultra — Temporary Root

Temporary root access for the U.S. Samsung Galaxy S22 Ultra, achieved without unlocking the bootloader or flashing modified firmware.

This project builds upon IonStack and KernelSU Next, adapted and successfully tested on the following firmware.

## Compatibility

| | Tested configuration |
|---|---|
| Device | Galaxy S22 Ultra |
| Model | SM-S908U |
| Firmware | S908USQU8GYJ1 |
| Android | 16 |
| One UI | 8 |
| Kernel | 5.10.236 |
| Bootloader | Locked, revision 8 |

## Features

- Temporary root access.
- KernelSU Next superuser management.
- Application-level root permissions.
- SELinux enforcing during managed root operation.
- No modified firmware installation.

## Downloads

Public rooting package pending release.

## Screenshots

<details>
<summary>View screenshots</summary>

![KernelSU Next reports Working](images/kernelsu-next-working.webp)

![An ordinary Android application displays uid=0(root)](images/ordinary-app-root-identity.webp)

![The test application's Superuser permission is switched off](images/superuser-permission-revoked.webp)

</details>

## Limitations

Root does not survive a full device restart. Other firmware versions and device variants have not been tested.

## Credits

Developed by Xplosiv Octopus with AI assistance, building upon the work of IonStack and KernelSU Next contributors.
