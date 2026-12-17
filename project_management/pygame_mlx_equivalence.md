# Graphics-operation equivalence review

The subject permits a similar library only when each used function has an MLX
equivalent. This is an implementation comparison, not a campus approval.
All runtime pygame calls live in `pacman/graphics.py`; tests also use events.

| Runtime call / property | Corresponding operation |
|---|---|
| `pygame.display.init()` | `mlx_init` |
| `display.set_mode((w,h))` | `mlx_new_window` |
| `display.set_caption(title)` | Window title argument of `mlx_new_window` |
| `pygame.Surface((w,h), flags)` | `mlx_new_image`; RGBA image storage |
| `Surface.get_width/get_height` | Dimensions retained with an MLX image |
| `Surface.get_at/set_at` | Pixel access through `mlx_get_data_addr` |
| `Surface.fill` for clearing | `mlx_clear_window` for the black background |
| `Surface.blit` | `mlx_put_image_to_window` |
| `pygame.image.load` | Image file loader; XPM in classic Linux MLX, PNG in MLX42 |
| `pygame.event.get` | Keyboard/close event delivery via MLX hooks |
| `pygame.display.flip` | Frame presentation at the graphical loop boundary |
| `pygame.quit` | Release images, window and display |

Constants describe event codes and image data. Scaling, tinting, rectangles
and text composition use our own pixel loops. Text uses a bitmap atlas; the
runtime does not use a font renderer. The text cache is bounded to 256 entries.
No pygame transform, drawing, sprite, collision, clock, mixer or sound APIs
are used by gameplay. ASCII name validation matches the bitmap font.

## Interpretation that still needs campus confirmation

Classic Linux MiniLibX and MLX42 differ. PNG/RGBA matches MLX42's texture model;
classic Linux MiniLibX uses XPM and has different transparency behavior.
Queued events and frame presentation correspond to loop/hook operations,
not identically named one-to-one API calls. Window naming happens only at
initialization, where MLX accepts a title argument.

If your campus requires strict one-function-to-one-function equivalence to
classic Linux MLX specifically, this document cannot certify pygame acceptance.
Confirm the accepted MLX variant. If native MLX is required, replace this
adapter and image/input plumbing; gameplay can remain unchanged. The current
backend is pygame, not native MLX.

## Primary references

- [Classic Linux MLX header](https://github.com/42Paris/minilibx-linux/blob/master/mlx.h)
- [Official MLX42 project](https://github.com/codam-coding-college/MLX42)
- [MLX42 images](https://github.com/codam-coding-college/MLX42/blob/master/docs/Images.md)

The sources support the primitive-operation comparison; course staff decide
whether it satisfies their evaluation rule.
