import { NextResponse } from "next/server";

import { parseCompanionRequestBody, workshopScriptPath } from "@/lib/workshop-clean-payload";

import { parseCliJsonLine, runPythonScript } from "@/lib/workshop-python";



interface CompanionCliResponse {

  ok: boolean;

  companionIntro?: string;

  companionMessages?: string[];

  lowConfidenceNote?: string;

  error?: string;

}



const JSON_UTF8_HEADERS = { "Content-Type": "application/json; charset=utf-8" } as const;



export async function POST(request: Request): Promise<NextResponse> {

  try {

    const body = (await request.json()) as {

      widthMm?: number;

      productType?: string;

      materialIntent?: string;

      /** @deprecated migration payloads legacy. */

      useCase?: string;

      cleaning?: { denoise?: number; smooth?: number };

    };



    const parsed = parseCompanionRequestBody(body);



    const args = [

      "--width-mm",

      String(parsed.widthMm),

      "--product-type",

      parsed.productType,

      "--material-intent",

      parsed.materialIntent,

      "--fine-details",

      "true",

    ];



    const { code, stdout, stderr } = await runPythonScript(

      workshopScriptPath("workshop_companion_cli.py"),

      args,

      request.signal,

    );



    if (code !== 0) {

      return NextResponse.json(

        {

          ok: false,

          error: stderr.trim() || "Companion indisponible.",

          errorCode: "companion_failed",

        },

        { status: 500, headers: JSON_UTF8_HEADERS },

      );

    }



    const payload = parseCliJsonLine<CompanionCliResponse>(stdout);

    if (!payload?.ok) {

      return NextResponse.json(payload ?? { ok: false, error: "Companion illisible." }, {

        status: 500,

        headers: JSON_UTF8_HEADERS,

      });

    }

    return NextResponse.json(payload, { headers: JSON_UTF8_HEADERS });

  } catch (error) {

    const message = error instanceof Error ? error.message : "Companion indisponible.";

    return NextResponse.json(

      { ok: false, error: message, errorCode: "companion_error" },

      { status: 500, headers: JSON_UTF8_HEADERS },

    );

  }

}


