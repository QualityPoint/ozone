import { afterEach, describe, expect, it, vi } from "vitest"

import { CHANGED, postMethod } from "../http"

describe("postMethod", () => {
	afterEach(() => vi.unstubAllGlobals())

	function stub() {
		const target = Object.assign(new EventTarget(), { csrf_token: "token" })
		vi.stubGlobal("window", target)
		vi.stubGlobal(
			"fetch",
			vi.fn(
				async () =>
					new Response(JSON.stringify({ message: { ok: true } }), {
						status: 200,
					}),
			),
		)
		const changed = vi.fn()
		target.addEventListener(CHANGED, changed)
		return changed
	}

	it("announces a change after a POST", async () => {
		const changed = stub()
		expect(await postMethod("ozone.api.portal.update_profile")).toEqual({
			ok: true,
		})
		expect(changed).toHaveBeenCalledTimes(1)
	})

	it("stays quiet for a change no summary shows (the user's language)", async () => {
		const changed = stub()
		await postMethod(
			"ozone.api.portal.set_language",
			{ lang: "en" },
			{ quiet: true },
		)
		expect(changed).not.toHaveBeenCalled()
	})
})
