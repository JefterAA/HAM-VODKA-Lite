use super::*;

fn runtime() -> std::mem::ManuallyDrop<Runtime> {
    // This stub owns no SDK context to destroy.
    std::mem::ManuallyDrop::new(Runtime {
        context: Mutex::new(Upscaler {
            handle: std::ptr::null_mut(),
            gap: false,
        }),
    })
}

fn step(runtime: &Runtime, requested: bool, result: u32) -> bool {
    let mut observed = None;
    let (code, reset) = runtime
        .context
        .lock()
        .unwrap()
        .record(requested, |_, flag| {
            observed = Some(flag);
            result
        });
    assert_eq!(code, result);
    assert_eq!(observed, Some(reset));
    reset
}

#[test]
fn only_a_successful_dispatch_consumes_a_gap() {
    let a = runtime();
    let b = runtime();
    assert!(!step(&a, false, ffx::OK));
    a.missed();
    assert!(!step(&b, false, ffx::OK));
    assert!(step(&a, false, ffx::ERROR));
    assert!(step(&a, false, ffx::ERROR));
    assert!(step(&a, false, ffx::OK));
    assert!(!step(&a, false, ffx::OK));
    assert!(!step(&a, false, ffx::ERROR));
    assert!(step(&a, false, ffx::OK));
    assert!(step(&a, true, ffx::OK));
    assert!(!step(&a, false, ffx::OK));
}

#[test]
fn a_failed_title_reset_is_retried_on_the_next_success() {
    let ctx = runtime();
    assert!(step(&ctx, true, ffx::ERROR));
    assert!(step(&ctx, false, ffx::OK));
    assert!(!step(&ctx, false, ffx::OK));
}

#[test]
#[ignore = "requires a D3D12 device and signed FidelityFX binaries under LARP_FSR_PATH"]
fn native_aa_recovers_from_a_missed_dispatch() {
    check_recovery([320, 192], [320, 192], 0.0, 16.67);
}

#[test]
#[ignore = "requires a D3D12 device and signed FidelityFX binaries under LARP_FSR_PATH"]
fn ham_720p_recovers_from_a_missed_dispatch() {
    check_recovery([640, 368], [1280, 720], 0.1, 50.0);
}

#[test]
#[ignore = "requires D3D12 and signed FidelityFX binaries under LARP_FSR_PATH"]
fn ham22_balance_720p_history() {
    check_recovery([640, 368], [1280, 720], 0.2, 50.0);
}

#[test]
#[ignore = "requires D3D12 and signed FidelityFX binaries under LARP_FSR_PATH"]
fn ham22_detail_720p_history() {
    // 54% rounded to the nearest whole 16x16 tiles.
    check_recovery([688, 384], [1280, 720], 0.2, 50.0);
}

fn check_recovery(size: [u32; 2], display: [u32; 2], sharpness: f32, frame_ms: f32) {
    use crate::host::transition;
    use windows::Win32::Graphics::{Direct3D12::*, Dxgi::Common::*};
    let center = ((display[1] / 2) * display[0] + display[0] / 2) as usize;
    let host = crate::host::host().unwrap();
    let device = &host.device;
    println!("{}", prepare().unwrap());
    let desc = CreateUpscale {
        header: Header::new(ffx::CREATE_UPSCALE),
        flags: 0,
        max_render: size,
        max_upscale: display,
        message: None,
    };
    let run = |gap: bool, explicit: bool| {
        let (ctx, code) = create(std::ptr::from_ref(&desc).cast());
        assert_eq!(code, ffx::OK);
        let runtime = ctx.runtime.unwrap();
        println!("upscaler {:?}", version());
        let api = ffx::api().unwrap();
        // SAFETY: resources, descriptor storage, context and lists remain
        // live through the corresponding direct queue fence.
        unsafe {
            let rt = D3D12_RESOURCE_STATE_RENDER_TARGET;
            let read = D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE;
            let write = D3D12_RESOURCE_STATE_UNORDERED_ACCESS;
            let src = D3D12_RESOURCE_STATE_COPY_SOURCE;
            let make = |fmt, output| {
                let extent = if output { display } else { size };
                let mut resource: Option<ID3D12Resource> = None;
                let desc = D3D12_RESOURCE_DESC {
                    Dimension: D3D12_RESOURCE_DIMENSION_TEXTURE2D,
                    Width: extent[0] as u64,
                    Height: extent[1],
                    DepthOrArraySize: 1,
                    MipLevels: 1,
                    Format: fmt,
                    SampleDesc: DXGI_SAMPLE_DESC {
                        Count: 1,
                        Quality: 0,
                    },
                    Flags: if output {
                        D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS
                    } else {
                        D3D12_RESOURCE_FLAG_ALLOW_RENDER_TARGET
                    },
                    ..Default::default()
                };
                let heap = D3D12_HEAP_PROPERTIES {
                    Type: D3D12_HEAP_TYPE_DEFAULT,
                    ..Default::default()
                };
                device
                    .CreateCommittedResource(
                        &heap,
                        D3D12_HEAP_FLAG_NONE,
                        &desc,
                        if output { write } else { rt },
                        None,
                        &mut resource,
                    )
                    .unwrap();
                resource.unwrap()
            };
            let color = make(DXGI_FORMAT_R8G8B8A8_UNORM, false);
            let depth = make(DXGI_FORMAT_R32_FLOAT, false);
            let motion = make(DXGI_FORMAT_R16G16_FLOAT, false);
            let out = make(DXGI_FORMAT_R8G8B8A8_UNORM, true);
            let fence: ID3D12Fence = device.CreateFence(0, D3D12_FENCE_FLAG_NONE).unwrap();
            // These raw D3D12 textures bypass HostTexture::drop. Never feed their
            // recyclable COM addresses to the host's persistent RTV cache.
            let heap: ID3D12DescriptorHeap = device
                .CreateDescriptorHeap(&D3D12_DESCRIPTOR_HEAP_DESC {
                    Type: D3D12_DESCRIPTOR_HEAP_TYPE_RTV,
                    NumDescriptors: 3,
                    ..Default::default()
                })
                .unwrap();
            let step =
                device.GetDescriptorHandleIncrementSize(D3D12_DESCRIPTOR_HEAP_TYPE_RTV) as usize;
            let base = heap.GetCPUDescriptorHandleForHeapStart().ptr;
            let rtv = |slot: usize| D3D12_CPU_DESCRIPTOR_HANDLE {
                ptr: base + slot * step,
            };
            for (slot, tex) in [&color, &depth, &motion].into_iter().enumerate() {
                device.CreateRenderTargetView(tex, None, rtv(slot));
            }
            let mut frames = Vec::new();
            for n in 0..4u64 {
                if n == 2 && gap {
                    runtime.missed();
                }
                let allocator: ID3D12CommandAllocator = device
                    .CreateCommandAllocator(D3D12_COMMAND_LIST_TYPE_DIRECT)
                    .unwrap();
                let list: ID3D12GraphicsCommandList = device
                    .CreateCommandList(0, D3D12_COMMAND_LIST_TYPE_DIRECT, &allocator, None)
                    .unwrap();
                use windows::Win32::Foundation::RECT;
                let red = [0.8, 0.1, 0.1, 1.0];
                let blue = [0.1, 0.1, 0.8, 1.0];
                for (slot, tex, value) in [
                    (0, &color, blue),
                    (1, &depth, [0.5; 4]),
                    (2, &motion, [0.0; 4]),
                ] {
                    list.ClearRenderTargetView(rtv(slot), &value, None);
                    if slot == 0 {
                        // A one-pixel edge change across the missing frame, no motion vectors.
                        let rect = RECT {
                            left: 0,
                            top: 0,
                            right: (size[0] / 2) as i32 + i32::from(n >= 2),
                            bottom: size[1] as i32,
                        };
                        list.ClearRenderTargetView(rtv(slot), &red, Some(&[rect]));
                    }
                    list.ResourceBarrier(&[transition(tex, rt, read)]);
                }
                let mut resources = [ffx::Resource::NONE; 7];
                for (i, tex) in [&color, &depth, &motion].into_iter().enumerate() {
                    resources[i] = ffx::resource(tex, ffx::STATE_COMPUTE_READ);
                }
                resources[OUTPUT] = ffx::resource(&out, ffx::STATE_UNORDERED_ACCESS);
                let mut d = DispatchUpscale {
                    header: Header::new(ffx::DISPATCH_UPSCALE),
                    command_list: list.as_raw(),
                    resources,
                    jitter: [if n % 2 == 0 { 0.25 } else { -0.25 }, 0.0],
                    vectors_scale: [size[0] as f32, size[1] as f32],
                    render: size,
                    upscale: display,
                    sharpen: u8::from(sharpness > 0.0),
                    sharpness,
                    frame_ms,
                    pre_exposure: 1.0,
                    reset: 0,
                    planes: [0.1, 1000.0],
                    fov: 1.0,
                    meters: 1.0,
                    flags: 0,
                };
                let (code, reset) = runtime.context.lock().unwrap().record(
                    n == 0 || (n == 2 && explicit),
                    |handle, reset| {
                        d.reset = u8::from(reset);
                        (api.dispatch)(handle, &d.header)
                    },
                );
                assert_eq!(code, ffx::OK);
                assert_eq!(reset, n == 0 || (n == 2 && (gap || explicit)));
                for tex in [&color, &depth, &motion] {
                    list.ResourceBarrier(&[transition(tex, read, rt)]);
                }
                list.ResourceBarrier(&[transition(&out, write, src)]);
                let (buffer, footprint) = crate::capture::read_back(device, &list, &out).unwrap();
                list.ResourceBarrier(&[transition(&out, src, write)]);
                list.Close().unwrap();
                host.run_own(&list, &fence, n + 1).unwrap();
                let deadline = std::time::Instant::now() + std::time::Duration::from_secs(5);
                while fence.GetCompletedValue() < n + 1 {
                    assert!(std::time::Instant::now() < deadline);
                    std::thread::sleep(std::time::Duration::from_millis(1));
                }
                assert_eq!(fence.GetCompletedValue(), n + 1);
                let mut ptr = std::ptr::null_mut();
                buffer.Map(0, None, Some(&mut ptr)).unwrap();
                let mut pixels = Vec::with_capacity((display[0] * display[1]) as usize);
                for y in 0..display[1] as usize {
                    let offset =
                        footprint.Offset as usize + y * footprint.Footprint.RowPitch as usize;
                    let row = ptr.cast::<u8>().add(offset).cast::<[u8; 4]>();
                    let row = std::slice::from_raw_parts(row, display[0] as usize);
                    pixels.extend(row.iter().map(|p| [p[0], p[1], p[2]]));
                }
                buffer.Unmap(0, None);
                println!(
                    "frame {n}, reset {reset}, center {:?}",
                    pixels[center]
                );
                frames.push(pixels);
            }
            device.GetDeviceRemovedReason().unwrap();
            frames
        }
    };
    let baseline = run(false, false);
    let recovered = run(true, false);
    let reference = run(false, true);
    let changed = |a: &[[u8; 3]], b: &[[u8; 3]]| a.iter().zip(b).filter(|(x, y)| x != y).count();
    let mut discriminated = false;
    for n in 0..4 {
        let before = changed(&baseline[n], &reference[n]);
        discriminated |= n >= 2 && before > 0;
        let after = changed(&recovered[n], &reference[n]);
        println!(
            "frame {n}, RGB pixels differing from explicit reset: before {before}, after {after}"
        );
        assert_eq!(after, 0);
        let rgb = recovered[n][center];
        if size == display {
            assert!(rgb[if n < 2 { 2 } else { 0 }] > rgb[if n < 2 { 0 } else { 2 }]);
        } else {
            // The subpixel sample at the edge can blend both colours.
            let left = recovered[n][center - 8];
            let right = recovered[n][center + 8];
            assert!(left[0] > left[2] && right[2] > right[0]);
        }
    }
    assert!(discriminated, "control run did not exercise temporal history");
}

#[test]
#[ignore = "D3D12 and verified FSR required"]
fn ham27_history() {
    check_recovery([640, 368], [1280, 720], 0.4, 82.0);
}

#[test]
#[ignore = "D3D12 and verified FSR required"]
fn ham27_edges() {
    let size = [640u32, 368];
    let display = [1280u32, 720];
    let frame_ms = 82.0;
    for sharpness in [0.2f32, 0.3, 0.4, 0.5] {
    use crate::host::transition;
    use windows::Win32::Graphics::{Direct3D12::*, Dxgi::Common::*};
    let center = ((display[1] / 2) * display[0] + display[0] / 2) as usize;
    let host = crate::host::host().unwrap();
    let device = &host.device;
    println!("{}", prepare().unwrap());
    let desc = CreateUpscale {
        header: Header::new(ffx::CREATE_UPSCALE),
        flags: 0,
        max_render: size,
        max_upscale: display,
        message: None,
    };
    let run = |gap: bool, explicit: bool| {
        let (ctx, code) = create(std::ptr::from_ref(&desc).cast());
        assert_eq!(code, ffx::OK);
        let runtime = ctx.runtime.unwrap();
        println!("upscaler {:?}", version());
        let api = ffx::api().unwrap();
        // SAFETY: resources, descriptor storage, context and lists remain
        // live through the corresponding direct queue fence.
        unsafe {
            let rt = D3D12_RESOURCE_STATE_RENDER_TARGET;
            let read = D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE;
            let write = D3D12_RESOURCE_STATE_UNORDERED_ACCESS;
            let src = D3D12_RESOURCE_STATE_COPY_SOURCE;
            let make = |fmt, output| {
                let extent = if output { display } else { size };
                let mut resource: Option<ID3D12Resource> = None;
                let desc = D3D12_RESOURCE_DESC {
                    Dimension: D3D12_RESOURCE_DIMENSION_TEXTURE2D,
                    Width: extent[0] as u64,
                    Height: extent[1],
                    DepthOrArraySize: 1,
                    MipLevels: 1,
                    Format: fmt,
                    SampleDesc: DXGI_SAMPLE_DESC {
                        Count: 1,
                        Quality: 0,
                    },
                    Flags: if output {
                        D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS
                    } else {
                        D3D12_RESOURCE_FLAG_ALLOW_RENDER_TARGET
                    },
                    ..Default::default()
                };
                let heap = D3D12_HEAP_PROPERTIES {
                    Type: D3D12_HEAP_TYPE_DEFAULT,
                    ..Default::default()
                };
                device
                    .CreateCommittedResource(
                        &heap,
                        D3D12_HEAP_FLAG_NONE,
                        &desc,
                        if output { write } else { rt },
                        None,
                        &mut resource,
                    )
                    .unwrap();
                resource.unwrap()
            };
            let color = make(DXGI_FORMAT_R8G8B8A8_UNORM, false);
            let depth = make(DXGI_FORMAT_R32_FLOAT, false);
            let motion = make(DXGI_FORMAT_R16G16_FLOAT, false);
            let out = make(DXGI_FORMAT_R8G8B8A8_UNORM, true);
            let fence: ID3D12Fence = device.CreateFence(0, D3D12_FENCE_FLAG_NONE).unwrap();
            // These raw D3D12 textures bypass HostTexture::drop. Never feed their
            // recyclable COM addresses to the host's persistent RTV cache.
            let heap: ID3D12DescriptorHeap = device
                .CreateDescriptorHeap(&D3D12_DESCRIPTOR_HEAP_DESC {
                    Type: D3D12_DESCRIPTOR_HEAP_TYPE_RTV,
                    NumDescriptors: 3,
                    ..Default::default()
                })
                .unwrap();
            let step =
                device.GetDescriptorHandleIncrementSize(D3D12_DESCRIPTOR_HEAP_TYPE_RTV) as usize;
            let base = heap.GetCPUDescriptorHandleForHeapStart().ptr;
            let rtv = |slot: usize| D3D12_CPU_DESCRIPTOR_HANDLE {
                ptr: base + slot * step,
            };
            for (slot, tex) in [&color, &depth, &motion].into_iter().enumerate() {
                device.CreateRenderTargetView(tex, None, rtv(slot));
            }
            let mut frames = Vec::new();
            for n in 0..4u64 {
                if n == 2 && gap {
                    runtime.missed();
                }
                let allocator: ID3D12CommandAllocator = device
                    .CreateCommandAllocator(D3D12_COMMAND_LIST_TYPE_DIRECT)
                    .unwrap();
                let list: ID3D12GraphicsCommandList = device
                    .CreateCommandList(0, D3D12_COMMAND_LIST_TYPE_DIRECT, &allocator, None)
                    .unwrap();
                use windows::Win32::Foundation::RECT;

                // Static contrast chart. First row is a single edge; the
                // next rows have bars of one, two and four input pixels.
                for (slot, tex, value) in [
                    (0, &color, [0.25, 0.25, 0.25, 1.0]),
                    (1, &depth, [0.5; 4]),
                    (2, &motion, [0.0; 4]),
                ] {
                    list.ClearRenderTargetView(rtv(slot), &value, None);
                    if slot == 0 {
                        let mut rects = vec![RECT { left: 320, top: 0, right: 640, bottom: 92 }];
                        for (band, width) in [1i32, 2, 4].into_iter().enumerate() {
                            let top = (band as i32 + 1) * 92;
                            for left in (0..640).step_by(2 * width as usize) {
                                rects.push(RECT { left, top, right: left + width, bottom: top + 92 });
                            }
                        }
                        for rect in rects.chunks(1) {
                            list.ClearRenderTargetView(rtv(slot), &[0.75, 0.75, 0.75, 1.0], Some(rect));
                        }
                    }
                    list.ResourceBarrier(&[transition(tex, rt, read)]);
                }
                let mut resources = [ffx::Resource::NONE; 7];
                for (i, tex) in [&color, &depth, &motion].into_iter().enumerate() {
                    resources[i] = ffx::resource(tex, ffx::STATE_COMPUTE_READ);
                }
                resources[OUTPUT] = ffx::resource(&out, ffx::STATE_UNORDERED_ACCESS);
                let mut d = DispatchUpscale {
                    header: Header::new(ffx::DISPATCH_UPSCALE),
                    command_list: list.as_raw(),
                    resources,
                    jitter: [0.0, 0.0],
                    vectors_scale: [size[0] as f32, size[1] as f32],
                    render: size,
                    upscale: display,
                    sharpen: u8::from(sharpness > 0.0),
                    sharpness,
                    frame_ms,
                    pre_exposure: 1.0,
                    reset: 0,
                    planes: [0.1, 1000.0],
                    fov: 1.0,
                    meters: 1.0,
                    flags: 0,
                };
                let (code, reset) = runtime.context.lock().unwrap().record(
                    n == 0 || (n == 2 && explicit),
                    |handle, reset| {
                        d.reset = u8::from(reset);
                        (api.dispatch)(handle, &d.header)
                    },
                );
                assert_eq!(code, ffx::OK);
                assert_eq!(reset, n == 0 || (n == 2 && (gap || explicit)));
                for tex in [&color, &depth, &motion] {
                    list.ResourceBarrier(&[transition(tex, read, rt)]);
                }
                list.ResourceBarrier(&[transition(&out, write, src)]);
                let (buffer, footprint) = crate::capture::read_back(device, &list, &out).unwrap();
                list.ResourceBarrier(&[transition(&out, src, write)]);
                list.Close().unwrap();
                host.run_own(&list, &fence, n + 1).unwrap();
                let deadline = std::time::Instant::now() + std::time::Duration::from_secs(5);
                while fence.GetCompletedValue() < n + 1 {
                    assert!(std::time::Instant::now() < deadline);
                    std::thread::sleep(std::time::Duration::from_millis(1));
                }
                assert_eq!(fence.GetCompletedValue(), n + 1);
                let mut ptr = std::ptr::null_mut();
                buffer.Map(0, None, Some(&mut ptr)).unwrap();
                let mut pixels = Vec::with_capacity((display[0] * display[1]) as usize);
                for y in 0..display[1] as usize {
                    let offset =
                        footprint.Offset as usize + y * footprint.Footprint.RowPitch as usize;
                    let row = ptr.cast::<u8>().add(offset).cast::<[u8; 4]>();
                    let row = std::slice::from_raw_parts(row, display[0] as usize);
                    pixels.extend(row.iter().map(|p| [p[0], p[1], p[2]]));
                }
                buffer.Unmap(0, None);
                println!(
                    "frame {n}, reset {reset}, center {:?}",
                    pixels[center]
                );
                frames.push(pixels);
            }
            device.GetDeviceRemovedReason().unwrap();
            frames
        }
    };

        let frames = run(false, false);
        let row = |y: usize| &frames[3][y * 1280..(y+1) * 1280];
        let edge = row(90);
        let low = edge[400][0];
        let high = edge[880][0];
        assert!(low.abs_diff(64) <= 2 && high.abs_diff(191) <= 2);
        let halo = edge[620..660].iter().map(|p|
            low.saturating_sub(p[0]).max(p[0].saturating_sub(high))).max().unwrap();
        let mut bars = [0.0; 3];
        for (i, width) in [2, 4, 8].into_iter().enumerate() {
            let stripe = row(270 + i*180);
            let mut sum = 0i32;
            for x in 64..1216 {
                let sign = if (x / width) % 2 == 0 {1} else {-1};
                sum += sign * stripe[x][0] as i32;
            }
            bars[i] = sum as f64 / 576.0;
            assert!(bars[i] > 0.0);
        }
        println!("HAM27 strength={sharpness} low={low} high={high} halo={halo} bars={bars:?}");
    }
}

#[test]
#[ignore = "D3D12 + FSR"]
fn ham32_full_hd() {
    check_recovery([960, 544], [1920, 1080], 0.4, 75.0);
}

#[test]
#[ignore = "D3D12 + FSR"]
fn ham32_light_hd() {
    check_recovery([800, 448], [1920, 1080], 0.4, 75.0);
}
